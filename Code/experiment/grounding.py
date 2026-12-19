"""Grounding check: was each answer written from its own context?

Hashes (context_hash / prompt_hash / answer_hash) prove that the stored files agree
with each other; they do not prove that the answer text was produced from the
context recorded for it. If an answer generator saw another prompt's context (a
key written by hand under the wrong (question, config), or an agent that kept the
previous batch in memory), every hash still matches.

This module looks at the answer text itself. It takes the code identifiers the
answer mentions (backticked spans, snake_case and camelCase names) and measures
the share that occur in

- the answer's OWN packed context, and
- the packed context of every OTHER candidate:
  * "cross_config":   other configurations of the SAME question (a swap here is
                      invisible to graders: the answer still fits the question);
  * "cross_question": other questions under the SAME configuration (the answer
                      belongs to a different question).

A row is flagged when best_other - own >= MARGIN and own < OWN_MAX. Flags are a
warning for manual reading; they never change a score. Answers that say the
context is insufficient and only repeat names from the question are a known
source of false positives.

Known limits (also returned as `known_limits` in the report; quote them whenever
a detection rate is cited):

- MARGIN = 0.25 and OWN_MAX = 0.6 were chosen AFTER the suspicious rows of the
  2026-12-05 run were known, so the sensitivity measured on that run is optimistic.
- Known false negatives: I14/B3 and I15/B3 (their contexts overlap in `roles`;
  own coverage 0.82 and 0.94, so the own-context test never fires).
- Known false positives: I17/B1, T09/B0, L07/B0.
- The "best other" context found by the script is a hint, not the true source.
- A bare count such as "8/10 detected" is meaningless without these limits.

Second, context-independent check (`question_alignment`, added 2026-12-15, round 3):
the own-context test above is blind when two questions share most of their context
(I14/B3, I15/B3: both sit in `roles`). So the answer is also compared with the
QUESTION texts, which do not depend on any context:

- "idents_missing": the question names code identifiers (function / class names) and
  the answer mentions none of them;
- "other_question": the answer is lexically (tf-idf cosine over plain words) at least
  ALIGN_RATIO times as close to another question as to its own, by at least ALIGN_GAP.

Design status: this check was written AFTER the 11 mis-assigned rows of the 2026-12-05
run were known, and ALIGN_RATIO / ALIGN_GAP are round values fixed once; they were not
tuned until the 11 rows were all found. A sensitivity table (several settings) is kept in
the PK3' report. Detection on that run is therefore optimistic and must not be presented
as an independent validation. Flags are warnings for manual reading, like the rest.

Flag counts of `question_alignment` on the three frozen runs that carry answers (400 rows
each; recomputed 2026-12-15 with the question texts of the 2026-12-05 run): 2026-12-05: 41 flagged
rows (4 `idents_missing`, 38 `other_question`, overlaps counted once); 2026-11-28 and
2026-11-30 (same answers): 42; 2026-11-25: 56. That is roughly 10-14 % of all rows, also in runs
with no known mis-assigned row, so many flags are probably false positives (no flag in these runs was read by hand except the 11 known cases): short answers and answers of
the kind "the context does not contain ..." share few words with their own question. The check
is a prompt for manual reading, never a gate: do not stop a run on a flag, do not count flags as
errors, and do not report the 11/11 detection as a validation (see "Design status" above). The
30 flagged rows outside the 11 known cases of the 2026-12-05 run have not been read by hand.
"""
from __future__ import annotations

import math
import re
from collections import Counter

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
STOP = {"self", "none", "true", "false", "return", "async", "await", "value", "values", "string",
        "list", "dict", "this", "that", "with", "from", "when", "then", "which", "function",
        "method", "class", "file", "line", "lines", "context", "question", "answer", "provided",
        "error", "response", "request", "data", "type", "name"}

MARGIN = 0.25        # best_other - own must reach this
OWN_MAX = 0.6        # and own coverage must stay below this
MIN_IDENTS = 3       # answers naming fewer identifiers are not checked
ALIGN_RATIO = 1.5    # question_alignment: other question must be this many times closer ...
ALIGN_GAP = 0.05     # ... and closer by at least this much (cosine)

KNOWN_LIMITS = (
    "Thresholds (margin 0.25, own_max 0.6) were set after the suspicious rows were known, so "
    "sensitivity on the 2026-12-05 run is optimistic. Known false negatives: I14/B3 and I15/B3 "
    "(overlapping contexts in `roles`, own coverage 0.82 and 0.94). Known false positives: "
    "I17/B1, T09/B0, L07/B0. The reported 'best_other' is a hint, not the true source. "
    "Do not quote a detection count (e.g. 8/10) without these limits. "
    "The second check `question_alignment` (answer vs. question texts) was designed after the 11 "
    "mis-assigned rows were known; its detection on the 2026-12-05 run is optimistic and it has "
    "many false positives (41/400 rows flagged on 2026-12-05, 42/400 on 2026-11-28/30, 56/400 on "
    "2026-11-25, false positives are expected for short answers and 'the context does not contain ...' answers); it must not "
    "be used as a blocking gate; it also cannot see a swap between two questions that use the "
    "same words. Keep reading every flagged row by hand "
    "plus a random sample of unflagged rows."
)


def code_idents(text: str) -> set[str]:
    """Code-like identifiers named in an answer: every identifier inside `backticks`,
    plus bare snake_case / camelCase tokens anywhere in the text."""
    out: set[str] = set()
    for span in re.findall(r"`([^`]+)`", text):
        out |= set(IDENT.findall(span))
    for t in IDENT.findall(text):
        if "_" in t.strip("_") or re.search(r"[a-z][A-Z]", t):
            out.add(t)
    return {t for t in out if t.lower() not in STOP}


def coverage(idents: set[str], context: str) -> float:
    return sum(1 for t in idents if t in context) / len(idents) if idents else 0.0


_WORD = re.compile(r"[a-z][a-z0-9]{3,}")
_PLAIN_STOP = set("""that this with from which when what does how the and for are into have been will
would should their there them then than they about also each only other some such these those used uses
using while where whose your function method class file context provided answer question code trace
""".split())


def _words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _PLAIN_STOP]


def question_alignment(answers: dict[tuple[str, str], str], questions: dict[str, str],
                       ratio: float = ALIGN_RATIO, gap: float = ALIGN_GAP) -> dict:
    """Context-independent check: compare each answer with the question texts.
    `questions` maps question_id -> question text. Warning only."""
    n = len(questions)
    df: Counter = Counter()
    for t in questions.values():
        df.update(set(_words(t)))

    def vec(text: str) -> dict[str, float]:
        return {w: (1 + math.log(c)) * math.log(1 + n / (1 + df.get(w, 0)))
                for w, c in Counter(_words(text)).items()}

    def cos(a: dict, b: dict) -> float:
        den = math.sqrt(sum(x * x for x in a.values())) * math.sqrt(sum(x * x for x in b.values()))
        return sum(a[w] * b.get(w, 0.0) for w in a) / den if den else 0.0

    qvec = {qid: vec(t) for qid, t in questions.items()}
    q_idents = {qid: code_idents(t) for qid, t in questions.items()}
    missing, other = [], []
    checked = 0
    for (qid, cfg), text in sorted(answers.items()):
        if qid not in questions:
            continue
        checked += 1
        low = text.lower()
        if q_idents[qid] and not any(i.lower() in low for i in q_idents[qid]):
            missing.append({"pair": f"{qid}/{cfg}", "question_idents": sorted(q_idents[qid])[:6]})
        av = vec(text)
        own = cos(av, qvec[qid])
        best, best_q = 0.0, None
        for q2, v2 in qvec.items():
            if q2 != qid:
                c = cos(av, v2)
                if c > best:
                    best, best_q = c, q2
        if best_q and best > own * ratio and best - own >= gap:
            other.append({"pair": f"{qid}/{cfg}", "own": round(own, 2),
                          "closest_other_question": best_q, "other": round(best, 2)})
    flagged = sorted({r["pair"] for r in missing + other})
    return {
        "method": "answer compared with question texts (identifier mention; tf-idf cosine)",
        "thresholds": {"ratio": ratio, "gap": gap},
        "answers_checked": checked, "n_flagged": len(flagged), "flagged_pairs": flagged,
        "idents_missing": missing, "other_question": other,
        "note": "warning only; designed after the known mis-assigned rows; read flagged rows by hand",
    }


def check(answers: dict[tuple[str, str], str], contexts: dict[tuple[str, str], str],
          margin: float = MARGIN, own_max: float = OWN_MAX, min_idents: int = MIN_IDENTS,
          questions: dict[str, str] | None = None) -> dict:
    """answers / contexts are keyed by (question_id, config). Returns a JSON-ready
    report with every flagged row; nothing here is an error. `questions` (id -> text)
    is optional; when given, the context-independent `question_alignment` check runs."""
    flags: dict[str, list] = {"cross_config": [], "cross_question": []}
    checked = 0
    for (qid, cfg), text in sorted(answers.items()):
        own_ctx = contexts.get((qid, cfg))
        ids = code_idents(text)
        if own_ctx is None or len(ids) < min_idents:
            continue
        checked += 1
        own = coverage(ids, own_ctx)
        if own >= own_max:
            continue
        missing = sorted(t for t in ids if t not in own_ctx)
        for kind in ("cross_config", "cross_question"):
            best, best_pair = 0.0, None
            for (q2, c2), ctx in sorted(contexts.items()):
                same_question = q2 == qid and c2 != cfg
                same_config = c2 == cfg and q2 != qid
                if (kind == "cross_config" and same_question) or (kind == "cross_question" and same_config):
                    cov = coverage(ids, ctx)
                    if cov > best:
                        best, best_pair = cov, (q2, c2)
            if best_pair and best - own >= margin:
                flags[kind].append({
                    "pair": f"{qid}/{cfg}", "own": round(own, 2),
                    "best_other": f"{best_pair[0]}/{best_pair[1]}", "other": round(best, 2),
                    "n_idents": len(ids), "missing_from_own": missing[:8]})
    flagged = sorted({f["pair"] for rows in flags.values() for f in rows})
    return {
        "method": "identifier coverage of the answer in its own context vs. other contexts",
        "thresholds": {"margin": margin, "own_max": own_max, "min_idents": min_idents},
        "answers_checked": checked, "n_flagged": len(flagged), "flagged_pairs": flagged,
        "cross_config": flags["cross_config"], "cross_question": flags["cross_question"],
        "note": "warning only; flagged rows need manual reading and do not change any score",
        "known_limits": KNOWN_LIMITS,
        "question_alignment": (question_alignment(answers, questions) if questions
                               else {"run": False, "note": "no question texts supplied"}),
    }
