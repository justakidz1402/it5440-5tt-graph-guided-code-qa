"""Evidence metrics. Pure functions over units + gold symbol keys.

Coverage rule (identical for every configuration): a unit covers a gold symbol
when it is in the same file and its line span contains the symbol's first line.
"""
from __future__ import annotations

import random
from statistics import mean

import units as U


def gold_locations(gold_symbols: list[str]) -> dict[str, tuple[str, int]]:
    keys = U.symbol_keys()
    out = {}
    for g in gold_symbols:
        u = keys[g][0]
        out[g] = (u.file, u.start)
    return out


def covered(unit: U.Unit, loc: tuple[str, int]) -> bool:
    return unit.file == loc[0] and unit.start <= loc[1] <= unit.end


def unit_is_relevant(unit: U.Unit, locs: dict[str, tuple[str, int]]) -> bool:
    return any(covered(unit, loc) for loc in locs.values())


def evidence_metrics(ranked: list[U.Unit], packed: list[U.Unit], gold_symbols: list[str]) -> dict:
    locs = gold_locations(gold_symbols)
    gold_files = {f for f, _ in locs.values()}
    hit_syms = {g for g, loc in locs.items() if any(covered(u, loc) for u in packed)}
    packed_files = {u.file for u in packed}
    tok = [U.estimate_tokens(u.render()) for u in packed]
    rel_tok = sum(t for u, t in zip(packed, tok) if unit_is_relevant(u, locs))
    first = next((i for i, u in enumerate(ranked[:50]) if unit_is_relevant(u, locs)), None)
    m = {
        "sym_recall": len(hit_syms) / len(locs),
        "all_found": float(len(hit_syms) == len(locs)),
        "file_recall": len(gold_files & packed_files) / len(gold_files),
        "ctx_precision": rel_tok / sum(tok) if tok else 0.0,
        "mrr": 0.0 if first is None else 1.0 / (first + 1),
        "ctx_tokens": sum(tok),
        "n_units": len(packed),
    }
    for k in (1, 3, 5):
        m[f"hit@{k}"] = float(any(unit_is_relevant(u, locs) for u in ranked[:k]))
    return m


def answer_mentions(answer: str, gold_symbols: list[str]) -> float:
    """Share of gold symbols whose bare name (last dotted part) appears in the answer.

    Objective, judge-free signal of whether the answer names the right code;
    it says nothing about whether the explanation around the names is correct.
    """
    text = answer.lower()
    names = [g.split("::")[1].split(".")[-1].lower() for g in gold_symbols]
    return sum(1 for n in names if n in text) / len(names) if names else 0.0


# ── statistics ───────────────────────────────────────────────────────────────

def bootstrap_ci(values: list[float], iters: int = 2000, seed: int = 42, alpha: float = 0.05) -> tuple[float, float]:
    if not values:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    n = len(values)
    means = sorted(mean(rng.choices(values, k=n)) for _ in range(iters))
    return means[int(alpha / 2 * iters)], means[int((1 - alpha / 2) * iters) - 1]


def wilcoxon(a: list[float], b: list[float]) -> float:
    """Two-sided Wilcoxon signed-rank p-value on paired samples (1.0 if no difference)."""
    from scipy.stats import wilcoxon as _w
    diffs = [x - y for x, y in zip(a, b)]
    if all(d == 0 for d in diffs):
        return 1.0
    return float(_w(a, b, zero_method="wilcox", alternative="two-sided").pvalue)


def agreement_counts(r1: list[int], r2: list[int]) -> list[list[int]]:
    """Rows belong to grader 1 and columns to grader 2, both ordered 0, 1, 2."""
    if len(r1) != len(r2):
        raise ValueError("rating lists have different lengths")
    counts = [[0] * 3 for _ in range(3)]
    for x, y in zip(r1, r2):
        if any(type(score) is not int or score not in (0, 1, 2) for score in (x, y)):
            raise ValueError("ratings must be integers in {0, 1, 2}")
        counts[x][y] += 1
    return counts


def cohen_kappa(r1: list[int], r2: list[int], weighted: bool = True) -> float | None:
    """Return Cohen's kappa, or None for missing pairs or zero expected disagreement."""
    if not r1 or len(r1) != len(r2):
        return None
    counts = agreement_counts(r1, r2)
    rows = [sum(row) for row in counts]
    cols = [sum(col) for col in zip(*counts)]
    cells = [(i, j, abs(i - j) if weighted else int(i != j))
             for i in range(3) for j in range(3)]
    observed = sum(weight * counts[i][j] for i, j, weight in cells)
    expected = sum(weight * rows[i] * cols[j] for i, j, weight in cells)
    return 1 - len(r1) * observed / expected if expected else None
