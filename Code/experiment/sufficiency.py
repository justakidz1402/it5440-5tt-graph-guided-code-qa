"""Evidence sufficiency: human judgement of whether a packed context ALONE is
enough to support each point of the gold answer (P0-4g).

sym_recall (metrics.py) only checks that some packed unit contains the first
line of each gold symbol; it cannot tell whether the context actually holds
the code a developer needs. This module builds blind review sheets for a
stratified subsample and scores the returned sheets.

    python sufficiency.py sheet [run_dir] [--configs B1f,B3[,B1]]
    python sufficiency.py score [run_dir]

Rubric and procedure: docs/rubric-bang-chung-du.md.

`sheet` writes, into <run_dir>/sufficiency/:
  reviewer_1.csv   every sampled (question, config) context, own shuffle
  reviewer_2.csv   the 20% overlap (whole questions) for agreement, own shuffle
  reviewer_N_contexts.md  the same rows, readable (contexts are long)
  sufficiency_key.json    private: row code -> (question, config) + sample design
Returned copies are read as reviewer_N_result.csv (falling back to the sent
file). `score` writes <run_dir>/sufficiency/sufficiency_report.json.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import re
import secrets
import sys
from pathlib import Path
from statistics import mean

import config as C
import metrics as M
import units as U

TYPES = ("locate", "behavior", "trace", "impact")
PRIMARY = ("B1f", "B3")            # primary comparison (declared 2026-12-08, after the data; see ERRATA): B3 - B1f
SEED = 42
PER_TYPE = 6
OVERLAP = 0.20                     # share of sampled questions graded by both reviewers
SUBDIR = "sufficiency"
KEY_NAME = "sufficiency_key.json"
REPORT_NAME = "sufficiency_report.json"
COLUMNS = ["row", "question_id", "question", "gold_points", "n_points", "context",
           "point_scores", "label", "note"]

LABELS = {"đủ": 2, "một phần": 1, "thiếu": 0}
_LABEL_ALIASES = {"đủ": "đủ", "du": "đủ", "sufficient": "đủ", "2": "đủ",
                  "một phần": "một phần", "mot phan": "một phần", "partial": "một phần", "1": "một phần",
                  "thiếu": "thiếu", "thieu": "thiếu", "insufficient": "thiếu", "0": "thiếu"}


# ── gold points ──────────────────────────────────────────────────────────────

def split_points(answer: str, chain: bool = False) -> list[str]:
    """Split a gold answer into numbered points at sentence ends and semicolons.

    Only splits outside parentheses/brackets, and a '.', '!' or '?' only when
    followed by whitespace (so `core/security.py` or `hmac.new(` stay whole).
    With chain=True (trace questions) every hop of "A -> B -> C" is its own
    point; elsewhere "->" often means "maps to" and is kept inside the point.
    """
    points, buf, depth = [], [], 0
    text = answer.strip()
    for i, ch in enumerate(text):
        buf.append(ch)
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif depth == 0 and (ch == ";" or (ch in ".!?" and (i + 1 == len(text) or text[i + 1].isspace()))):
            prev = "".join(buf).rstrip(".!?;").split()[-1:] or [""]
            if ch == "." and prev[0].lower() in ("e.g", "i.e", "etc", "vs"):
                continue
            points.append("".join(buf))
            buf = []
    points.append("".join(buf))
    out = []
    for p in points:
        hops = _split_chain(p) if chain else [p]
        out += [h if i == 0 else "→ " + h for i, h in enumerate(hops)]
    out = [p.strip().rstrip(";").strip() for p in out]
    out = [p for p in out if any(ch.isalnum() for ch in p)]
    return out or [answer.strip()]


def _split_chain(text: str) -> list[str]:
    parts, buf, depth, i = [], [], 0, 0
    while i < len(text):
        ch = text[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        if depth == 0 and (text.startswith("->", i) or ch == "→"):
            parts.append("".join(buf).strip())
            buf = []
            i += 2 if ch == "-" else 1
            continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return [p for p in parts if p]


def format_points(points: list[str]) -> str:
    return "\n".join(f"{i}. {p}" for i, p in enumerate(points, 1))


# ── sample design ────────────────────────────────────────────────────────────

def sample_questions(questions: list[dict], per_type: int = PER_TYPE, seed: int = SEED) -> list[str]:
    """Stratified: `per_type` ids per question type, drawn with a fixed seed from sorted ids."""
    rng = random.Random(seed)
    chosen = []
    for t in TYPES:
        ids = sorted(q["id"] for q in questions if q["type"] == t)
        chosen += sorted(rng.sample(ids, min(per_type, len(ids))))
    return chosen


def overlap_questions(qids: list[str], questions: dict, share: float = OVERLAP, seed: int = SEED) -> list[str]:
    """ceil(share * n) whole questions, spread over types round-robin, for reviewer 2."""
    n = math.ceil(share * len(qids))
    rng = random.Random(seed + 1)
    by_type = {t: rng.sample([q for q in qids if questions[q]["type"] == t],
                             sum(questions[q]["type"] == t for q in qids)) for t in TYPES}
    out = []
    while len(out) < n and any(by_type.values()):
        for t in TYPES:
            if by_type[t] and len(out) < n:
                out.append(by_type[t].pop())
    return sorted(out)


# ── io helpers ───────────────────────────────────────────────────────────────

def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _units_by_uid() -> dict[str, U.Unit]:
    d = {u.uid: u for u in U.chunk_units()}
    d.update(U.symbol_index())
    return d


def _load(run_dir: Path) -> tuple[dict, dict]:
    q_path = run_dir / "questions.json"
    qs = {q["id"]: q for q in json.loads(q_path.read_text(encoding="utf-8"))["questions"]}
    retrieval = {(r["id"], r["config"]): r for r in _read_jsonl(run_dir / "retrieval.jsonl")}
    return qs, retrieval


def _write_md(path: Path, rows: list[dict]) -> None:
    parts = ["# Phiếu bằng chứng đủ — bản đọc\n",
             "Cùng mã dòng với tệp CSV. Chỉ điền điểm vào CSV. Rubric: docs/rubric-bang-chung-du.md\n"]
    for r in rows:
        parts.append(f"\n\n## {r['row']} — {r['question_id']}\n\n**Câu hỏi:** {r['question']}\n\n"
                     f"**Ý gold ({r['n_points']}):**\n\n{r['gold_points']}\n\n"
                     f"**Ngữ cảnh:**\n\n````text\n{r['context']}\n````\n")
    path.write_text("".join(parts), encoding="utf-8")


# ── sheet ────────────────────────────────────────────────────────────────────

def cmd_sheet(run_dir: Path, configs: tuple[str, ...] = PRIMARY, per_type: int = PER_TYPE,
              seed: int = SEED) -> dict:
    out = run_dir / SUBDIR
    targets = [out / n for n in (KEY_NAME, "reviewer_1.csv", "reviewer_2.csv")]
    if any(p.exists() for p in targets):
        raise ValueError(f"{out} already has sufficiency sheets; keep them and use a new folder")
    if not set(PRIMARY) <= set(configs):
        raise ValueError(f"configs must include the primary pair {PRIMARY}")
    qs, retrieval = _load(run_dir)
    qids = sample_questions(list(qs.values()), per_type, seed)
    overlap = overlap_questions(qids, qs, OVERLAP, seed)
    lookup = _units_by_uid()

    key_rows, rows = {}, []
    for qid in qids:
        q = qs[qid]
        points = split_points(q["answer"], chain=q["type"] == "trace")
        for cfg in configs:
            r = retrieval.get((qid, cfg))
            if r is None:
                raise ValueError(f"retrieval.jsonl has no row for {qid}/{cfg}")
            missing = [u for u in r["packed"] if u not in lookup]
            if missing:
                raise ValueError(f"{qid}/{cfg}: {len(missing)} packed ids not in the pinned corpus")
            context = U.render_context([lookup[u] for u in r["packed"]])
            code = "s_" + secrets.token_hex(8)
            while code in key_rows:
                code = "s_" + secrets.token_hex(8)
            key_rows[code] = {"id": qid, "config": cfg, "type": q["type"], "n_points": len(points),
                              "sym_recall": r.get("sym_recall"), "context_hash": _h(context),
                              "overlap": qid in overlap}
            rows.append({"row": code, "question_id": qid, "question": q["question"],
                         "gold_points": format_points(points), "n_points": len(points),
                         "context": context, "point_scores": "", "label": "", "note": ""})

    out.mkdir(parents=True, exist_ok=True)
    sysrand = random.SystemRandom()
    sheets = {1: rows, 2: [r for r in rows if key_rows[r["row"]]["overlap"]]}
    for n, sheet_rows in sheets.items():
        sheet_rows = list(sheet_rows)
        sysrand.shuffle(sheet_rows)
        with (out / f"reviewer_{n}.csv").open("x", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(sheet_rows)
        _write_md(out / f"reviewer_{n}_contexts.md", sheet_rows)
    key = {"meta": {"run_dir": run_dir.name, "seed": seed, "per_type": per_type, "configs": list(configs),
                    "primary": list(PRIMARY), "questions": qids, "overlap_questions": overlap,
                    "overlap_share": OVERLAP, "rubric": "docs/rubric-bang-chung-du.md",
                    "questions_hash": _h((run_dir / "questions.json").read_text(encoding="utf-8"))},
           "rows": key_rows}
    with (out / KEY_NAME).open("x", encoding="utf-8") as f:
        json.dump(key, f, indent=2, ensure_ascii=False)
    print(f"[sufficiency] {len(qids)} questions x {len(configs)} configs = {len(rows)} rows "
          f"(reviewer_2 overlap: {len(sheets[2])} rows) -> {out}")
    return key


# ── score ────────────────────────────────────────────────────────────────────

def parse_points(text: str, n: int, where: str) -> list[int] | None:
    vals = [v for v in re.split(r"[\s,;/|]+", text.strip()) if v]
    if not vals:
        return None
    if any(v not in ("0", "1", "2") for v in vals):
        raise ValueError(f"{where}: point_scores must be 0/1/2 values, got {text!r}")
    if len(vals) != n:
        raise ValueError(f"{where}: expected {n} point scores, got {len(vals)}")
    return [int(v) for v in vals]


def rule_label(points: list[int]) -> str:
    if all(p == 2 for p in points):
        return "đủ"
    if all(p == 0 for p in points):
        return "thiếu"
    return "một phần"


def parse_label(text: str, where: str) -> str | None:
    t = " ".join(text.strip().lower().split())
    if not t:
        return None
    if t not in _LABEL_ALIASES:
        raise ValueError(f"{where}: label must be đủ / một phần / thiếu, got {text!r}")
    return _LABEL_ALIASES[t]


def _returned(path: Path) -> Path:
    res = path.with_name(path.stem + "_result" + path.suffix)
    return res if res.exists() else path


def read_review(path: Path, key_rows: dict) -> dict:
    """code -> {"points": [..], "label": str, "rule": str, "override": bool} for graded rows."""
    out, seen = {}, set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if not {"row", "question_id", "point_scores", "label"} <= set(reader.fieldnames or []):
            raise ValueError(f"{path.name}: invalid CSV headers")
        for row in reader:
            where = f"{path.name}:{reader.line_num}"
            code = row["row"]
            if code not in key_rows:
                raise ValueError(f"{where}: unknown row {code}")
            if code in seen:
                raise ValueError(f"{where}: duplicate row {code}")
            seen.add(code)
            if row["question_id"] != key_rows[code]["id"]:
                raise ValueError(f"{where}: question_id does not match key for row {code}")
            pts = parse_points(row["point_scores"] or "", key_rows[code]["n_points"], where)
            lab = parse_label(row["label"] or "", where)
            if pts is None:
                if lab is not None:
                    raise ValueError(f"{where}: label without point_scores")
                continue
            rule = rule_label(pts)
            out[code] = {"points": pts, "label": lab or rule, "rule": rule,
                         "override": lab is not None and lab != rule,
                         "note": (row.get("note") or "").strip()}
    return out


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value on discordant counts b, c (binomial, p=0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _r(x):
    return round(x, 4) if isinstance(x, float) else x


def analyse(key: dict, review_1: dict, review_2: dict | None = None) -> dict:
    rows = key["rows"]
    configs = key["meta"]["configs"]
    graded = {code: rows[code] | review_1[code] for code in review_1}
    by_pair = {(v["id"], v["config"]): v for v in graded.values()}

    def suff(v):
        return float(v["label"] == "đủ")

    def frac(v):
        return sum(v["points"]) / (2 * len(v["points"]))

    per_config = {}
    for cfg in configs:
        vs = [v for v in graded.values() if v["config"] == cfg]
        if not vs:
            continue
        s = [suff(v) for v in vs]
        per_config[cfg] = {
            "n": len(vs),
            "prop_sufficient": _r(mean(s)), "prop_sufficient_ci95": [_r(x) for x in M.bootstrap_ci(s)],
            "prop_at_least_partial": _r(mean(float(v["label"] != "thiếu") for v in vs)),
            "mean_point_fraction": _r(mean(frac(v) for v in vs)),
            "labels": {lab: sum(v["label"] == lab for v in vs) for lab in LABELS},
            "by_type": {t: {"n": len(tv), "prop_sufficient": _r(mean(suff(v) for v in tv))}
                        for t in TYPES if (tv := [v for v in vs if v["type"] == t])},
        }

    paired = {}
    for other in [c for c in configs if c != "B3"]:
        qids = sorted({q for q, c in by_pair if c == "B3"} & {q for q, c in by_pair if c == other})
        if not qids:
            continue
        a = [by_pair[(q, "B3")] for q in qids]
        b = [by_pair[(q, other)] for q in qids]
        b_only = sum(suff(x) == 1 and suff(y) == 0 for x, y in zip(a, b))
        o_only = sum(suff(x) == 0 and suff(y) == 1 for x, y in zip(a, b))
        fa, fb = [frac(x) for x in a], [frac(y) for y in b]
        la, lb = [LABELS[x["label"]] for x in a], [LABELS[y["label"]] for y in b]
        diffs = [x - y for x, y in zip(fa, fb)]
        paired[f"B3-{other}"] = {
            "n_questions": len(qids),
            "primary": other == "B1f",
            "diff_prop_sufficient": _r((b_only - o_only) / len(qids)),
            "discordant": {"B3_only_sufficient": b_only, f"{other}_only_sufficient": o_only},
            "mcnemar_exact_p": _r(mcnemar_exact(b_only, o_only)),
            "diff_mean_point_fraction": _r(mean(diffs)),
            "diff_mean_point_fraction_ci95": [_r(x) for x in M.bootstrap_ci(diffs)],
            "wilcoxon_point_fraction_p": _r(M.wilcoxon(fa, fb)),
            "wilcoxon_label_p": _r(M.wilcoxon([float(x) for x in la], [float(y) for y in lb])),
        }

    with_recall = [v for v in graded.values() if v.get("sym_recall") is not None]
    full = [v for v in with_recall if v["sym_recall"] >= 1.0]
    part = [v for v in with_recall if v["sym_recall"] < 1.0]
    vs_recall = {
        "n": len(with_recall),
        "table": {f"sym_recall={'1' if r == 'full' else '<1'}": {lab: sum(v["label"] == lab for v in grp)
                                                                for lab in LABELS}
                  for r, grp in (("full", full), ("partial", part))},
        "recall1_not_sufficient": sum(v["label"] != "đủ" for v in full),
        "recall1_not_sufficient_rate": _r(mean(float(v["label"] != "đủ") for v in full)) if full else None,
        "recall_lt1_but_sufficient": sum(v["label"] == "đủ" for v in part),
        "binary_agreement": _r(mean(float((v["sym_recall"] >= 1.0) == (v["label"] == "đủ"))
                                    for v in with_recall)) if with_recall else None,
        "examples_recall1_not_sufficient": sorted(f"{v['id']}/{v['config']}" for v in full
                                                  if v["label"] != "đủ"),
    }

    agreement = None
    if review_2:
        common = sorted(set(review_1) & set(review_2))
        l1 = [LABELS[review_1[c]["label"]] for c in common]
        l2 = [LABELS[review_2[c]["label"]] for c in common]
        p1 = [p for c in common for p in review_1[c]["points"]]
        p2 = [p for c in common for p in review_2[c]["points"]]
        k_l, k_p = M.cohen_kappa(l1, l2), M.cohen_kappa(p1, p2)
        agreement = {
            "n_rows": len(common), "n_points": len(p1),
            "label_exact_agreement": _r(mean(float(x == y) for x, y in zip(l1, l2))) if common else None,
            "label_kappa_linear": _r(k_l), "label_confusion": M.agreement_counts(l1, l2),
            "point_kappa_linear": _r(k_p),
        }

    expected = len(rows)
    return {
        "schema_version": 1,
        "status": "final" if len(graded) == expected else "partial",
        "n_graded": len(graded), "n_total": expected,
        "primary_reviewer": "reviewer_1",
        "design": key["meta"],
        "label_overrides": sorted(f"{v['id']}/{v['config']}" for v in graded.values() if v["override"]),
        "per_config": per_config,
        "paired": paired,
        "vs_sym_recall": vs_recall,
        "agreement_overlap": agreement,
    }


def cmd_score(run_dir: Path) -> dict:
    out = run_dir / SUBDIR
    key = json.loads((out / KEY_NAME).read_text(encoding="utf-8"))
    paths = {n: _returned(out / f"reviewer_{n}.csv") for n in (1, 2)}
    if not paths[1].exists():
        raise ValueError(f"missing {paths[1]}")
    r1 = read_review(paths[1], key["rows"])
    r2 = read_review(paths[2], key["rows"]) if paths[2].exists() else None
    report = analyse(key, r1, r2)
    report["files_read"] = {f"reviewer_{n}": p.name for n, p in paths.items() if p.exists()}
    (out / REPORT_NAME).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    prim = report["paired"].get("B3-B1f", {})
    print(f"[sufficiency] {report['status']}: {report['n_graded']}/{report['n_total']} graded; "
          f"B3-B1f diff={prim.get('diff_prop_sufficient')} (McNemar p={prim.get('mcnemar_exact_p')})")
    return report


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    cfgs = PRIMARY
    if "--configs" in args:
        i = args.index("--configs")
        cfgs = tuple(args[i + 1].split(","))
        args = args[:i] + args[i + 2:]
    target = Path(args[1]) if len(args) > 1 else C.RESULTS_DIR
    try:
        if cmd == "sheet":
            cmd_sheet(target, cfgs)
        elif cmd == "score":
            cmd_score(target)
        else:
            print(__doc__)
    except (ValueError, KeyError, csv.Error, OSError) as exc:
        sys.exit(f"[sufficiency] {exc}")
