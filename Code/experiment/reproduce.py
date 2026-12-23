"""Verify a frozen run directory without Ollama, Claude or (where possible) the corpus.

    python reproduce.py                                   # runs/2026-12-05-80q-qwen3-claude
    python reproduce.py runs/<run_id>

The run directory is copied to a temporary folder and every step runs on that
copy, so the frozen files are never rewritten. Checks:

1. kappa   - recompute Cohen's kappa from grader_*_result.csv + grading_key.json
             (run.cmd_kappa --final) and compare with the stored grading_report.json;
2. report  - rebuild REPORT.md with report.py from retrieval/answers/judge/
             sensitivity/manifest + the recomputed grading report, and compare
             section by section with the stored REPORT.md (a section present on
             only one side FAILs; report.py omits RQ3 when the run has no user
             study data);
3. linkcheck - needs the pinned corpus + graph (config.CORPUS_DIR / GRAPH_PATH):
             rebuild every context from the packed unit ids, check the evidence
             chain and compare the hashes with the stored linkage.jsonl.
             SKIP with a message when the corpus is not available.
4. human   - runs re-graded with regrade.py (no grading_key.json in the run): recompute
             kappa, per-config means and RQ1/RQ2 from human_scores.csv and compare with
             the stored human_report.json. SKIP when the run has neither file.

Prints PASS / FAIL / SKIP per check; exit code 1 when any check FAILs.

Supported runs: those whose stored REPORT.md was written by the current
report.py, i.e. runs/2026-12-05-80q-qwen3-claude and later runs. Older runs
(2026-11-23 .. 2026-11-30) were reported by earlier report.py versions, so their
'report' sections FAIL by design (2026-11-23 has no 'hops' in its sensitivity
rows and stops with KeyError); see their README.md for known caveats.
Never edit files in runs/* after freezing: corrections go to ERRATA.md.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import config as C
import run

DEFAULT_RUN = C.ROOT / "runs" / "2026-12-05-80q-qwen3-claude"
KAPPA_FIELDS = ("status", "n_graded", "n_total", "kappa", "observed_agreement",
                "confusion_matrix", "by_config")
# Output-file names in run.py; report.py imports some of them by name.
RUN_FILES = {"RETRIEVAL": "retrieval.jsonl", "ANSWERS": "answers.jsonl", "JUDGE": "judge.jsonl",
             "SHEET": "grading_sheet.csv", "GRADER_1": "grader_1.csv", "GRADER_2": "grader_2.csv",
             "SHEET_KEY": "grading_key.json", "GRADING_REPORT": "grading_report.json",
             "USER_STUDY": "user_study.csv", "USER_STUDY_REPORT": "user_study_report.json",
             "SENSITIVITY": "b3_sensitivity.jsonl", "MANIFEST": "manifest.json"}


@contextlib.contextmanager
def pointed_at(d: Path):
    """Temporarily point run.py / report.py / config at directory d."""
    import report
    saved = [(C, "RESULTS_DIR", C.RESULTS_DIR), (C, "QUESTIONS_PATH", C.QUESTIONS_PATH)]
    for mod in (run, report):
        saved += [(mod, n, getattr(mod, n)) for n in RUN_FILES if hasattr(mod, n)]
    try:
        C.RESULTS_DIR = d
        if (d / "questions.json").exists():
            C.QUESTIONS_PATH = d / "questions.json"
        for mod in (run, report):
            for name, fname in RUN_FILES.items():
                if hasattr(mod, name):
                    setattr(mod, name, d / fname)
        yield
    finally:
        for mod, name, value in saved:
            setattr(mod, name, value)


# The "- Models used:" line of REPORT.md restates manifest["models_used"], and the answer /
# judge parts of it were edited after freezing (team's post-hoc declaration of the model
# names, "confirmed by team 2026-12-14"; commit 8ea835c; see ERRATA.md E1), while the stored
# REPORT.md still shows the older wording. Only those two parts are ignored: everything up
# to the `answer:` part (the `embedding:` part) is still compared, and so is every other line
# (the "- Ollama digests:" line, corpus commit, graph size, units, token budget, all tables).
MODELS_PREFIX = "- Models used:"
DECLARED_LATER_MARKER = "(answer/judge model names declared later: ignored)"
_ANSWER_PART = re.compile(r"(?:(?<=- Models used:)\s*|;\s*)answer:")


def strip_declared_later(text: str) -> str:
    """Cut the `answer:` / `judge:` part off the "- Models used:" line (post-hoc
    declaration); the `embedding:` part and all other lines are kept as they are."""
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith(MODELS_PREFIX):
            m = _ANSWER_PART.search(line)
            if m:
                head = line[:m.start()]
                line = head + (" " if head.endswith(":") else "; ") + DECLARED_LATER_MARKER
        out.append(line)
    return "\n".join(out)


def _sections(text: str) -> dict[str, str]:
    """Split a REPORT.md into {heading: body}; the preamble is keyed '(header)'."""
    out, head, buf = {}, "(header)", []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            out[head] = "\n".join(buf).strip()
            head, buf = line[3:].strip(), []
        else:
            buf.append(line)
    out[head] = "\n".join(buf).strip()
    return out


def check_kappa(work: Path, frozen: Path) -> tuple[str, str]:
    stored_path = frozen / "grading_report.json"
    if not stored_path.exists() or not (frozen / "grading_key.json").exists():
        return "SKIP", "no grading_report.json / grading_key.json in the run"
    sheet_names = ("grading_sheet.csv", "grader_1.csv", "grader_1_result.csv",
                   "grader_2.csv", "grader_2_result.csv")
    if not any((frozen / n).exists() for n in sheet_names):
        return "SKIP", ("no grading sheet in the run (removed for HAFC confidentiality, "
                         "see ERRATA.md E11; a private copy is kept outside this repo)")
    stored = json.loads(stored_path.read_text(encoding="utf-8"))
    with contextlib.redirect_stdout(io.StringIO()):
        new = run.cmd_kappa(require_final=True)
    diff = [f for f in KAPPA_FIELDS if new.get(f) != stored.get(f)]
    if diff:
        return "FAIL", "differs in " + ", ".join(f"{f}: {stored.get(f)} -> {new.get(f)}" for f in diff)
    return "PASS", f"kappa={new['kappa']} ({new['n_graded']}/{new['n_total']} paired), by_config identical"


def check_report(work: Path, frozen: Path) -> list[tuple[str, str, str]]:
    import report
    stored_path = frozen / "REPORT.md"
    if not stored_path.exists():
        return [("report", "SKIP", "no REPORT.md in the run")]
    if not (frozen / "answers.jsonl").exists():
        return [("report", "SKIP", "no answers.jsonl in the run (removed for HAFC "
                 "confidentiality, see ERRATA.md E11; a private copy is kept outside this repo)")]
    with contextlib.redirect_stdout(io.StringIO()):
        report.main()
    new = _sections(strip_declared_later((work / "REPORT.md").read_text(encoding="utf-8")))
    old = _sections(strip_declared_later(stored_path.read_text(encoding="utf-8")))
    results = []
    for head in old:
        name = f"report: {head}"
        if new.get(head) == old[head]:
            results.append((name, "PASS", "identical"))
        else:
            results.append((name, "FAIL", "recomputed section differs from stored REPORT.md"))
    for head in new.keys() - old.keys():
        results.append((f"report: {head}", "FAIL", "recomputed section missing from stored REPORT.md"))
    return results


def check_human(frozen: Path) -> tuple[str, str]:
    import regrade
    scores, stored_path = frozen / regrade.HUMAN_SCORES, frozen / regrade.HUMAN_REPORT
    if not scores.exists() or not stored_path.exists():
        return "SKIP", f"no {regrade.HUMAN_SCORES} / {regrade.HUMAN_REPORT} in the run"
    questions = {q["id"]: q for q in json.loads((frozen / "questions.json").read_text(encoding="utf-8"))["questions"]}
    new = json.loads(json.dumps(regrade.human_summary(regrade.read_human_scores(scores), questions)))
    stored = json.loads(stored_path.read_text(encoding="utf-8"))
    diff = sorted(k for k in new.keys() | stored.keys() if new.get(k) != stored.get(k))
    if diff:
        return "FAIL", "differs in " + ", ".join(diff)
    rq1 = new["secondary_answer_human"]["RQ1"]
    return "PASS", (f"kappa={new['kappa_new_rows']['kappa']} ({new['n_paired']} rows), "
                    f"RQ1 {rq1['diff']:+.4f} p_holm={rq1['p_holm']}; identical to stored")


def check_linkage(work: Path, frozen: Path) -> tuple[str, str]:
    if not C.GRAPH_PATH.exists() or not C.CORPUS_DIR.exists():
        return "SKIP", (f"corpus/graph not found ({C.GRAPH_PATH}); the HAFC corpus is proprietary "
                        "and not shipped - set EXP_CORPUS_DIR to a copy of the pinned corpus to run it")
    if not (frozen / "answers.jsonl").exists():
        return "SKIP", ("no answers.jsonl in the run (removed for HAFC confidentiality, "
                         "see ERRATA.md E11; a private copy is kept outside this repo)")
    import linkcheck
    rep = linkcheck.check(work)
    if not rep["ok"]:
        return "FAIL", f"{rep['n_errors']} broken link(s): " + "; ".join(rep["errors"][:3])
    stored_path = frozen / "linkage.jsonl"
    if not stored_path.exists():
        return "PASS", f"{rep['pairs']} pairs OK (no stored linkage.jsonl to compare)"
    old = run.read_jsonl(stored_path)
    new = run.read_jsonl(work / "linkage.jsonl")
    if old != new:
        bad = [o.get("question_id", "?") + "/" + o.get("config", "?")
               for o, n in zip(old, new) if o != n]
        fields = sorted({k for o, n in zip(old, new) for k in o.keys() | n.keys() if o.get(k) != n.get(k)})
        return "FAIL", (f"{len(bad) or abs(len(old) - len(new))} row(s) differ from stored linkage.jsonl "
                        f"(fields: {', '.join(fields)})")
    return "PASS", f"{rep['pairs']} pairs OK; every context/prompt/answer hash equals stored linkage.jsonl"


def verify(run_dir: Path) -> list[tuple[str, str, str]]:
    run_dir = run_dir.resolve()
    if not (run_dir / "retrieval.jsonl").exists():
        raise SystemExit(f"[reproduce] {run_dir} is not a run directory (no retrieval.jsonl)")
    results = []
    with tempfile.TemporaryDirectory(prefix="reproduce_") as tmp:
        work = Path(tmp) / run_dir.name
        shutil.copytree(run_dir, work)
        with pointed_at(work):
            # kappa first: the rebuilt REPORT.md must use the recomputed grading report
            if (work / "grading_key.json").exists():
                (work / "grading_report.json").unlink(missing_ok=True)
            results.append(("kappa", *check_kappa(work, run_dir)))
            results += check_report(work, run_dir)
            results.append(("linkcheck", *check_linkage(work, run_dir)))
            results.append(("human", *check_human(run_dir)))
    return results


def main(argv: list[str]) -> int:
    run_dir = Path(argv[0]) if argv else DEFAULT_RUN
    if not run_dir.is_absolute() and not run_dir.exists():
        run_dir = C.ROOT / run_dir
    print(f"[reproduce] {run_dir}")
    results = verify(run_dir)
    for name, status, detail in results:
        print(f"{status:4}  {name} - {detail}")
    failed = sum(s == "FAIL" for _, s, _ in results)
    print(f"[reproduce] {sum(s == 'PASS' for _, s, _ in results)} PASS, {failed} FAIL, "
          f"{sum(s == 'SKIP' for _, s, _ in results)} SKIP")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
