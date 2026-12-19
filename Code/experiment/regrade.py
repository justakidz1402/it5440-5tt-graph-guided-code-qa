"""Blind re-grading kit for the regenerated answers (plan item 1.2).

Builds the blinded sheets for the two human graders, keeps the key in a separate
file, logs when each sheet was sent and received, and (once the sheets come
back) computes agreement and the before/after tables. It never touches
`runs/*/`: the old run is read-only input and every output goes to a new
directory outside `runs/`. Only `export` writes into a run, and only into one whose
manifest still says `"frozen": false` (two files: human_scores.csv, human_report.json).

    python regrade.py sheet --answers <new>/results/answers.jsonl \\
        --old-run runs/2026-12-05-80q-qwen3-claude --out <dir>
    python regrade.py log   --out <dir> --grader G1 --event sent
    python regrade.py log   --out <dir> --grader G1 --event received
    python regrade.py score --out <dir> --old-run runs/2026-12-05-80q-qwen3-claude
    python regrade.py export --out <dir> --run runs/<new run>   # human_scores.csv + human_report.json

Design choices (see docs/report/ke-hoach-sua-danh-gia-lan-2.md, 1.2):

* Seed: by default a fresh random 63-bit seed is drawn with `secrets` and
  stored in `regrade_key.json` (meta). The code (answer-id) generator is then
  also `SystemRandom`, so the key cannot be rebuilt from public source. Pass
  `--seed N` only to reproduce a sheet on purpose; then codes follow the seed.
* The sheet has no configuration column. Each grader gets all new rows plus
  >= 20 "decoy" rows: old answers (05/12 run) that two graders already scored.
  Decoys are drawn with the seed above, stratified by the old mean score, and
  never from the suspect rows listed in docs/report/danh-sach-dong-nghi-van.md.
  They are only drawn from rows both old graders scored, with no condition on
  whether they agreed, so agreement on decoys is not inflated by selection.
* Which new grader is which old grader is unknown (open item H4), so the decoy
  kappa is reported against each old grader separately; no mapping is assumed.
* The before/after tables mix two generation protocols (old: subagent flow,
  new: isolated `claude -p` calls). The report says so; B3 - B1f is reported
  with a CI and no direction is claimed here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import analysis as A
import metrics as M
import retrievers as R
import run as RUN

ROOT = Path(__file__).resolve().parent

# Suspect rows of the 05/12 run (docs/report/danh-sach-dong-nghi-van.md, 15/12/2026).
# Row = (question id, config). Override/extend with --exclude FILE (JSON list of "ID/CFG").
MISASSIGNED = ["H06/B3", "H07/B3", "I13/B3", "I14/B3", "I15/B3", "T18/B3",
               "T19/B3", "T20/B3", "L13/B0", "L14/B0", "L15/B0"]
LEAK_P0 = ["H08/B0", "H08/B2", "L15/B2", "T10/B0"]
LEAK_P1 = ["I04/B1", "I04/B2"]
LEAK_P2 = ["T20/B1", "I17/B1", "T09/B0", "L07/B0"]
SUSPECT_GROUPS = {"misassigned_11": MISASSIGNED, "leak_p0_4": LEAK_P0, "leak_p1_2": LEAK_P1}
# Rows that must never be used as decoys: every row the list has ever flagged.
DECOY_EXCLUDED = set(MISASSIGNED + LEAK_P0 + LEAK_P1 + LEAK_P2)

MIN_DECOYS = 20
DEFAULT_DECOYS = 24
GRADER_RE = re.compile(r"^G\d{1,2}$")
SHEET_COLUMNS = ["row", "question_id", "question", "reference_answer", "system_answer", "score", "note"]


def _split(row: str) -> tuple[str, str]:
    qid, cfg = row.split("/")
    return qid, cfg


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _check_out(out: Path) -> Path:
    out = out.resolve()
    try:
        out.relative_to((ROOT / "runs").resolve())
    except ValueError:
        return out
    raise ValueError(f"refusing to write under runs/: {out}")


def _load_questions(path: Path) -> dict[str, dict]:
    return {q["id"]: q for q in json.loads(path.read_text(encoding="utf-8"))["questions"]}


def _load_new_answers(path: Path, questions: dict, allow_partial: bool = False) -> list[dict]:
    rows = _read_jsonl(path)
    seen = set()
    for r in rows:
        if not isinstance(r.get("answer"), str) or not r["answer"].strip():
            raise ValueError(f"empty or invalid answer: {r.get('id')}/{r.get('config')}")
        if r["id"] not in questions:
            raise ValueError(f"unknown question id: {r['id']}")
        pair = (r["id"], r["config"])
        if pair in seen:
            raise ValueError(f"duplicate question/config pair: {pair}")
        seen.add(pair)
    if not allow_partial and seen != {(q, c) for q in questions for c in R.CONFIGS}:
        raise ValueError("new answers must cover every question/config pair (or pass --allow-partial)")
    return rows


# ── old human scores ─────────────────────────────────────────────────────────

def old_scores(old_run: Path) -> dict[tuple[str, str], tuple[int | None, int | None]]:
    """(id, config) -> (grader 1 score, grader 2 score) from the returned old sheets."""
    key = json.loads((old_run / "grading_key.json").read_text(encoding="utf-8"))
    per = []
    for n in (1, 2):
        sent = old_run / f"grader_{n}.csv"
        ret = sent.with_name(sent.stem + "_result.csv")
        per.append(RUN.read_grades(ret if ret.exists() else sent, key, ("score",)))
    return {(key[c]["id"], key[c]["config"]): (per[0][c][0], per[1][c][0]) for c in key}


def _mean_pair(p: tuple[int | None, int | None]) -> float | None:
    return mean(p) if None not in p else None


# ── decoy selection ──────────────────────────────────────────────────────────

def pick_decoys(pool: list[tuple[str, str, float]], n: int, rng: random.Random) -> list[tuple[str, str, float]]:
    """Stratified (by old mean score) draw of n rows: proportional, largest remainder,
    at least one per stratum when n allows; deterministic for a given rng state."""
    if n > len(pool):
        raise ValueError(f"only {len(pool)} eligible decoy rows, need {n}")
    strata: dict[float, list] = {}
    for item in sorted(pool):
        strata.setdefault(round(item[2] * 2) / 2, []).append(item)
    keys = sorted(strata)
    alloc = {k: 0 for k in keys}
    if n >= len(keys):
        alloc = {k: 1 for k in keys}
    left = n - sum(alloc.values())
    total = len(pool)
    quota = {k: left * len(strata[k]) / total for k in keys}
    for k in keys:
        alloc[k] += min(int(quota[k]), len(strata[k]) - alloc[k])
    left = n - sum(alloc.values())
    for k in sorted(keys, key=lambda k: (-(quota[k] - int(quota[k])), k)):
        if left <= 0:
            break
        if alloc[k] < len(strata[k]):
            alloc[k] += 1
            left -= 1
    while left > 0:  # leftover only if rounding was blocked by small strata
        k = next(k for k in keys if alloc[k] < len(strata[k]))
        alloc[k] += 1
        left -= 1
    chosen = []
    for k in keys:
        chosen += rng.sample(strata[k], alloc[k])
    return sorted(chosen)


# ── sheet ────────────────────────────────────────────────────────────────────

def build_sheet(answers_path: Path, old_run: Path, out: Path, questions_path: Path | None = None,
                n_decoys: int = DEFAULT_DECOYS, seed: int | None = None, n_graders: int = 2,
                extra_exclude: list[str] | None = None, allow_partial: bool = False,
                allow_few_decoys: bool = False) -> dict:
    out = _check_out(out)
    seed_given = seed is not None
    if seed is None:
        seed = secrets.randbits(63)
    if n_decoys < MIN_DECOYS and not allow_few_decoys:
        raise ValueError(f"need at least {MIN_DECOYS} decoy rows (got {n_decoys})")
    questions = _load_questions(questions_path or old_run / "questions.json")
    new = _load_new_answers(answers_path, questions, allow_partial)
    old_answers = {(a["id"], a["config"]): a["answer"] for a in _read_jsonl(old_run / "answers.jsonl")}
    scores = old_scores(old_run)
    excluded = {_split(x) for x in DECOY_EXCLUDED | set(extra_exclude or [])}
    pool = []
    for pair, p in scores.items():
        m = _mean_pair(p)
        if m is not None and pair in old_answers and pair not in excluded:
            pool.append((pair[0], pair[1], m))
    decoys = pick_decoys(pool, n_decoys, random.Random(f"{seed}:decoys"))

    code_rng = random.Random(f"{seed}:codes") if seed_given else random.SystemRandom()
    codes: set[str] = set()

    def new_code() -> str:
        while True:
            c = "r_" + f"{code_rng.getrandbits(128):032x}"
            if c not in codes:
                codes.add(c)
                return c

    key_rows: dict[str, dict] = {}
    sheet_rows = []
    for a in sorted(new, key=lambda r: (r["id"], r["config"])):
        c = new_code()
        key_rows[c] = {"id": a["id"], "config": a["config"], "source": "new"}
        q = questions[a["id"]]
        sheet_rows.append((c, a["id"], q["question"], q["answer"], a["answer"], "", ""))
    for qid, cfg, m in decoys:
        c = new_code()
        o1, o2 = scores[(qid, cfg)]
        key_rows[c] = {"id": qid, "config": cfg, "source": "decoy", "old_scores": [o1, o2], "old_mean": m}
        q = questions[qid]
        sheet_rows.append((c, qid, q["question"], q["answer"], old_answers[(qid, cfg)], "", ""))

    out.mkdir(parents=True, exist_ok=True)
    sheets = [out / f"grader_{i}.csv" for i in range(1, n_graders + 1)]
    others = [out / "regrade_key.json", out / "grading_log.jsonl"]
    if any(t.exists() for t in sheets + others):
        raise ValueError("regrade files already exist in the output directory; use a fresh one")
    meta = {"schema_version": 1, "seed": seed, "seed_source": "user" if seed_given else "random",
            "n_new": len(new), "n_decoys": len(decoys),
            "n_graders": n_graders, "answers_sha256": hashlib.sha256(answers_path.read_bytes()).hexdigest(),
            "old_run": old_run.name, "excluded_from_decoys": sorted("/".join(p) for p in excluded),
            "note": "Key file: keep apart from the sheets; do not send to graders."}
    # Write everything into a temp dir inside `out`, then move the files in; any failure
    # removes the temp dir and whatever was already moved, so no half-built kit remains.
    tmp = Path(tempfile.mkdtemp(prefix=".regrade-tmp-", dir=out))
    moved: list[Path] = []
    try:
        for i in range(1, n_graders + 1):
            order = list(sheet_rows)
            random.Random(f"{seed}:order:{i}").shuffle(order)
            with (tmp / f"grader_{i}.csv").open("x", encoding="utf-8-sig", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(SHEET_COLUMNS)
                w.writerows(order)
        (tmp / "regrade_key.json").write_text(
            json.dumps({"meta": meta, "rows": key_rows}, indent=2, ensure_ascii=False), encoding="utf-8")
        with (tmp / "grading_log.jsonl").open("x", encoding="utf-8") as fh:
            for i in range(1, n_graders + 1):
                fh.write(json.dumps({"event": "template", "grader": f"G{i}", "sheet": f"grader_{i}.csv",
                                     "rows": len(sheet_rows), "ts_sent": None, "ts_received": None,
                                     "channel": None, "note": None}, ensure_ascii=False) + "\n")
        for name in [p.name for p in sheets + others]:
            os.replace(tmp / name, out / name)
            moved.append(out / name)
    except BaseException:
        for p in moved:
            p.unlink(missing_ok=True)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"rows_per_grader": len(sheet_rows), "n_new": len(new), "n_decoys": len(decoys),
            "out": str(out)}


# ── log ──────────────────────────────────────────────────────────────────────

def log_event(out: Path, grader: str, event: str, ts: str | None = None, channel: str | None = None,
              note: str | None = None) -> dict:
    out = _check_out(out)
    if not GRADER_RE.match(grader):
        raise ValueError("grader must be a code like G1 (no names)")
    if event not in ("sent", "received"):
        raise ValueError("event must be 'sent' or 'received'")
    path = out / "grading_log.jsonl"
    if not path.exists():
        raise ValueError("grading_log.jsonl missing; run sheet first")
    if ts is None:
        ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    else:
        datetime.fromisoformat(ts)  # validate only; the coordinator supplies real times
    rec = {"event": event, "grader": grader, "ts": ts, "channel": channel, "note": note}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


# ── score ────────────────────────────────────────────────────────────────────

def _returned(sent: Path) -> Path:
    r = sent.with_name(sent.stem + "_result" + sent.suffix)
    return r if r.exists() else sent


def _kappa(a: list[int], b: list[int]) -> dict:
    k = M.cohen_kappa(a, b) if a else None
    agree = sum(x == y for x, y in zip(a, b)) / len(a) if a else None
    return {"n": len(a), "kappa": None if k is None else round(k, 4),
            "agreement": None if agree is None else round(agree, 4)}


def _pair_lists(g_a: dict, g_b: dict, codes) -> tuple[list[int], list[int]]:
    xs, ys = [], []
    for c in codes:
        a, b = g_a.get(c), g_b.get(c)
        if a is not None and b is not None:
            xs.append(a)
            ys.append(b)
    return xs, ys


def _group_before_after(old_mean: dict, new_mean: dict, rows: list[str]) -> dict:
    out = {}
    for row in rows:
        pair = _split(row)
        out[row] = {"before": old_mean.get(pair), "after": new_mean.get(pair)}
    done = [v for v in out.values() if v["before"] is not None and v["after"] is not None]
    return {"rows": out, "n_complete": len(done),
            "mean_before": round(mean(v["before"] for v in done), 4) if done else None,
            "mean_after": round(mean(v["after"] for v in done), 4) if done else None}


def _contrast_block(values: dict, questions: dict) -> dict | None:
    if not values.get("B3") or not values.get("B1f"):
        return None
    c = A.contrast(values, "B3", "B1f")
    cl = A.cluster_bootstrap(values, questions, [("B3-B1f", "B3", "B1f")])["B3-B1f"]
    return {"n": c["n"], "mean_B3": c["mean_a"], "mean_B1f": c["mean_b"], "diff": c["diff"],
            "ci95_question": c["ci95"], "ci95_cluster": cl["ci95_cluster"], "wilcoxon_p": c["p"]}


def score(out: Path, old_run: Path, questions_path: Path | None = None) -> dict:
    out = _check_out(out)
    kf = json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))
    key = kf["rows"]
    n_g = kf["meta"]["n_graders"]
    questions = _load_questions(questions_path or old_run / "questions.json")
    grades: dict[str, dict[str, int | None]] = {}
    for i in range(1, n_g + 1):
        g = RUN.read_grades(_returned(out / f"grader_{i}.csv"), key, ("score",))
        grades[f"G{i}"] = {c: v[0] for c, v in g.items()}
    new_codes = [c for c, k in key.items() if k["source"] == "new"]
    dec_codes = [c for c, k in key.items() if k["source"] == "decoy"]
    paired_all = [c for c in key if all(grades[g][c] is not None for g in grades)]

    report: dict = {"schema_version": 1,
                    "status": "final" if len(paired_all) == len(key) else "partial",
                    "n_rows": len(key), "n_paired_all_graders": len(paired_all),
                    "protocol_note": "Old rows: subagent generation flow (05/12). New rows: isolated claude -p "
                                     "calls. The before/after tables compare two generation protocols. "
                                     "Decoy kappa is a test-retest of the same person on old answers, not "
                                     "agreement between two people. Graders may recognise decoys by their "
                                     "older wording, so decoy agreement can be inflated."}
    if n_g >= 2:
        g1, g2 = grades["G1"], grades["G2"]
        report["kappa_between_graders"] = {
            "all_rows": _kappa(*_pair_lists(g1, g2, key)),
            "new_rows": _kappa(*_pair_lists(g1, g2, new_codes)),
            "decoy_rows": _kappa(*_pair_lists(g1, g2, dec_codes))}
    decoy = {}
    for g, gr in grades.items():
        for j in (0, 1):
            xs, ys = [], []
            for c in dec_codes:
                old_s, new_s = key[c]["old_scores"][j], gr[c]
                if old_s is not None and new_s is not None:
                    xs.append(old_s)
                    ys.append(new_s)
            d = _kappa(xs, ys)
            d["mean_new_minus_old"] = round(mean(y - x for x, y in zip(xs, ys)), 4) if xs else None
            decoy[f"{g}_vs_old_grader_{j + 1}"] = d
    report["decoy_kappa_new_vs_old"] = decoy
    report["decoy_note"] = ("which new grader is which old grader is unknown; each is compared with "
                            "both old graders; the old score is each old grader's own score")

    old = old_scores(old_run)
    old_mean = {p: _mean_pair(v) for p, v in old.items()}
    new_mean = {}
    for c in new_codes:
        if all(grades[g][c] is not None for g in grades):
            new_mean[(key[c]["id"], key[c]["config"])] = mean(grades[g][c] for g in grades)
    by_cfg = {}
    for cfg in sorted({k["config"] for k in key.values()}):
        b = [v for (i, c), v in old_mean.items() if c == cfg and v is not None]
        a = [v for (i, c), v in new_mean.items() if c == cfg]
        by_cfg[cfg] = {"before_mean": round(mean(b), 4) if b else None, "before_n": len(b),
                       "after_mean": round(mean(a), 4) if a else None, "after_n": len(a)}
    report["by_config_before_after"] = by_cfg
    report["suspect_rows_before_after"] = {name: _group_before_after(old_mean, new_mean, rows)
                                           for name, rows in SUSPECT_GROUPS.items()}

    def values(src: dict) -> dict[str, dict[str, float]]:
        v: dict[str, dict[str, float]] = {}
        for (qid, cfg), s in src.items():
            if s is not None:
                v.setdefault(cfg, {})[qid] = s
        return v

    report["b3_minus_b1f"] = {
        "before": _contrast_block(values(old_mean), questions),
        "after": _contrast_block(values(new_mean), questions),
        "note": "Report both with their CIs. No direction is claimed from this table alone: if a CI "
                "contains 0 write 'not distinguishable'. 'Before' contains the 11 misassigned rows."}
    path = out / "regrade_report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    report["_written"] = str(path)
    return report


HUMAN_SCORES = "human_scores.csv"
HUMAN_REPORT = "human_report.json"
HUMAN_COLUMNS = ["question_id", "config", "g1", "g2"]


def human_summary(rows: list[dict], questions: dict) -> dict:
    """Kappa, per-config means and the RQ1/RQ2 family from de-blinded new-row scores.

    rows: dicts with question_id, config, g1, g2 (int or None). Only rows scored by both
    graders count. Same statistics as analysis.analyse uses for the 05/12 run."""
    both = [r for r in rows if r["g1"] is not None and r["g2"] is not None]
    values: dict[str, dict[str, float]] = {c: {} for c in A.CONFIGS}
    for r in both:
        values[r["config"]][r["question_id"]] = (r["g1"] + r["g2"]) / 2
    return {"schema_version": 1, "n_rows": len(rows), "n_paired": len(both),
            "kappa_new_rows": _kappa([r["g1"] for r in both], [r["g2"] for r in both]),
            "human_mean_per_config": {c: round(mean(v.values()), 4) for c, v in values.items() if v},
            "secondary_answer_human": A.family(values, A.CONFIRMATORY),
            "cluster_bootstrap": A.cluster_bootstrap(values, questions, A.CONFIRMATORY),
            "note": "new rows only (decoys excluded); score = mean of G1 and G2"}


def read_human_scores(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return [{"question_id": r["question_id"], "config": r["config"],
                 "g1": int(r["g1"]) if r["g1"] != "" else None,
                 "g2": int(r["g2"]) if r["g2"] != "" else None} for r in csv.DictReader(fh)]


def export_scores(out: Path, run_dir: Path) -> dict:
    """De-blind the new rows into run_dir/human_scores.csv (no codes, no answers, no decoys)
    and write run_dir/human_report.json. The key and the graded sheets stay in `out`."""
    kf = json.loads((_check_out(out) / "regrade_key.json").read_text(encoding="utf-8"))
    key = kf["rows"]
    if json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")).get("frozen") is not False:
        raise SystemExit(f"[regrade] {run_dir} is frozen (or has no manifest); not writing into it")
    grades = {}
    for i in (1, 2):
        g = RUN.read_grades(_returned(out / f"grader_{i}.csv"), key, ("score",))
        grades[i] = {c: v[0] for c, v in g.items()}
    rows = sorted(({"question_id": k["id"], "config": k["config"], "g1": grades[1][c], "g2": grades[2][c]}
                   for c, k in key.items() if k["source"] == "new"),
                  key=lambda r: (r["question_id"], A.CONFIGS.index(r["config"])))
    with (run_dir / HUMAN_SCORES).open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=HUMAN_COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: "" if r[k] is None else r[k] for k in HUMAN_COLUMNS})
    questions = _load_questions(run_dir / "questions.json")
    rep = human_summary(read_human_scores(run_dir / HUMAN_SCORES), questions)
    (run_dir / HUMAN_REPORT).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return rep


# ── CLI ──────────────────────────────────────────────────────────────────────

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet", help="build blinded sheets + key + log template")
    s.add_argument("--answers", type=Path, required=True)
    s.add_argument("--old-run", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--questions", type=Path)
    s.add_argument("--decoys", type=int, default=DEFAULT_DECOYS)
    s.add_argument("--seed", type=int, default=None,
                   help="reproduce a sheet on purpose; default: fresh random seed stored in the key")
    s.add_argument("--graders", type=int, default=2)
    s.add_argument("--exclude", type=Path, help="JSON list of extra 'ID/CFG' rows never used as decoys")
    s.add_argument("--allow-partial", action="store_true")
    lg = sub.add_parser("log", help="append a sent/received timestamp (real clock unless --ts)")
    lg.add_argument("--out", type=Path, required=True)
    lg.add_argument("--grader", required=True)
    lg.add_argument("--event", required=True, choices=["sent", "received"])
    lg.add_argument("--ts")
    lg.add_argument("--channel")
    lg.add_argument("--note")
    sc = sub.add_parser("score", help="kappa, decoy kappa, before/after tables")
    sc.add_argument("--out", type=Path, required=True)
    sc.add_argument("--old-run", type=Path, required=True)
    sc.add_argument("--questions", type=Path)
    ex = sub.add_parser("export", help="write de-blinded human_scores.csv + human_report.json into a run")
    ex.add_argument("--out", type=Path, required=True)
    ex.add_argument("--run", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "export":
        rep = export_scores(a.out, a.run)
        print(f"[regrade] {rep['n_paired']}/{rep['n_rows']} paired rows -> {a.run / HUMAN_SCORES}, {HUMAN_REPORT}")
        return 0
    if a.cmd == "sheet":
        extra = json.loads(a.exclude.read_text(encoding="utf-8")) if a.exclude else None
        res = build_sheet(a.answers, a.old_run, a.out, a.questions, a.decoys, a.seed, a.graders,
                          extra, a.allow_partial)
        print(f"[regrade] {res['rows_per_grader']} rows per grader "
              f"({res['n_new']} new + {res['n_decoys']} decoys) -> {res['out']}")
    elif a.cmd == "log":
        print(json.dumps(log_event(a.out, a.grader, a.event, a.ts, a.channel, a.note), ensure_ascii=False))
    else:
        rep = score(a.out, a.old_run, a.questions)
        print(f"[regrade] {rep['status']}: {rep['n_paired_all_graders']}/{rep['n_rows']} rows graded by all; "
              f"report -> {rep['_written']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
