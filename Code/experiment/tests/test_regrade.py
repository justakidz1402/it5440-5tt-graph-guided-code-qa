"""Tests for regrade.py (blind re-grading kit). Synthetic data only; nothing under runs/."""
from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import metrics as M  # noqa: E402
import regrade as G  # noqa: E402
import retrievers as R  # noqa: E402

SUSPECT_IDS = sorted({r.split("/")[0] for r in G.DECOY_EXCLUDED})
QIDS = sorted(set(SUSPECT_IDS) | {f"Q{i:02d}" for i in range(1, 9)})
HEADER = ["row", "question_id", "question", "reference_answer", "system_answer", "score", "note"]


def _write_sheet(path: Path, rows: list[tuple]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(rows)


def make_old_run(base: Path) -> Path:
    """Synthetic 05/12-style run: questions, answers, key, two returned sheets."""
    d = base / "old"
    d.mkdir()
    rng = random.Random(7)
    (d / "questions.json").write_text(json.dumps({"questions": [
        {"id": q, "question": f"question {q}?", "answer": f"reference {q}", "gold_symbols": [f"f.py::{q}"]}
        for q in QIDS]}), encoding="utf-8")
    answers, key = [], {}
    sheets = {1: [], 2: []}
    for q in QIDS:
        for cfg in R.CONFIGS:
            code = "r_" + hashlib.sha256(f"{q}{cfg}".encode()).hexdigest()[:32]
            key[code] = {"id": q, "config": cfg}
            answers.append({"id": q, "config": cfg, "answer": f"old answer {q} {cfg}"})
            base_score = rng.choice([0, 1, 2, 2, 2])
            s2 = min(2, max(0, base_score + rng.choice([0, 0, 0, 1, -1])))
            for n, s in ((1, base_score), (2, s2)):
                sheets[n].append((code, q, f"question {q}?", f"reference {q}", f"old answer {q} {cfg}", s, ""))
    (d / "answers.jsonl").write_text("\n".join(json.dumps(a) for a in answers), encoding="utf-8")
    (d / "grading_key.json").write_text(json.dumps(key), encoding="utf-8")
    for n in (1, 2):
        _write_sheet(d / f"grader_{n}.csv", [r[:5] + ("", "") for r in sheets[n]])
        _write_sheet(d / f"grader_{n}_result.csv", sheets[n])
    return d


def make_new_answers(base: Path, drop: tuple[str, str] | None = None) -> Path:
    path = base / "new_answers.jsonl"
    rows = [{"id": q, "config": c, "answer": f"new answer {q} {c}"} for q in QIDS for c in R.CONFIGS
            if (q, c) != drop]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


@pytest.fixture()
def env(tmp_path):
    old = make_old_run(tmp_path)
    return tmp_path, old, make_new_answers(tmp_path)


def build(env, **kw):
    base, old, answers = env
    out = base / "regrade_out"
    res = G.build_sheet(answers, old, out, **kw)
    return out, res


def read_sheet(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def fill(out: Path, fn, graders=(1, 2)) -> None:
    """Write grader_N_result.csv by calling fn(grader_no, key_entry, code) -> score string."""
    key = json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
    for n in graders:
        rows = read_sheet(out / f"grader_{n}.csv")
        for r in rows:
            r["score"] = fn(n, key[r["row"]], r["row"])
        with (out / f"grader_{n}_result.csv").open("w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=HEADER)
            w.writeheader()
            w.writerows(rows)


# ── sheet ────────────────────────────────────────────────────────────────────

def test_sheet_has_no_config_column_and_key_is_separate(env):
    out, res = build(env)
    for n in (1, 2):
        rows = read_sheet(out / f"grader_{n}.csv")
        assert list(rows[0].keys()) == HEADER
        assert len(rows) == res["rows_per_grader"] == len(QIDS) * len(R.CONFIGS) + res["n_decoys"]
        head = (out / f"grader_{n}.csv").read_text(encoding="utf-8-sig").splitlines()[0]
        assert "config" not in head and "source" not in head
    assert (out / "regrade_key.json").exists()
    assert "decoy" not in (out / "grader_1.csv").read_text(encoding="utf-8")


def test_two_graders_get_different_order_same_codes(env):
    out, _ = build(env)
    r1 = [r["row"] for r in read_sheet(out / "grader_1.csv")]
    r2 = [r["row"] for r in read_sheet(out / "grader_2.csv")]
    assert sorted(r1) == sorted(r2) and r1 != r2


def test_at_least_20_decoys_none_suspect(env):
    out, res = build(env)
    key = json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
    decoys = [k for k in key.values() if k["source"] == "decoy"]
    assert res["n_decoys"] == len(decoys) >= G.MIN_DECOYS
    assert not any(f"{k['id']}/{k['config']}" in G.DECOY_EXCLUDED for k in decoys)
    assert all(None not in k["old_scores"] for k in decoys)
    for r in read_sheet(out / "grader_1.csv"):  # decoys carry the OLD text, new rows the NEW text
        k = key[r["row"]]
        assert r["system_answer"].startswith("old answer" if k["source"] == "decoy" else "new answer")


def test_decoys_stratified_over_old_scores(env):
    out, _ = build(env)
    key = json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
    strata = {round(k["old_mean"] * 2) / 2 for k in key.values() if k["source"] == "decoy"}
    pool = {round(((a + b) / 2) * 2) / 2 for (q, c), (a, b) in G.old_scores(env[1]).items()
            if f"{q}/{c}" not in G.DECOY_EXCLUDED}
    assert strata == pool


def test_too_few_decoys_refused_unless_allowed(env):
    base, old, answers = env
    with pytest.raises(ValueError, match="at least"):
        G.build_sheet(answers, old, base / "o1", n_decoys=19)
    assert G.build_sheet(answers, old, base / "o2", n_decoys=5, allow_few_decoys=True)["n_decoys"] == 5


def test_seed_makes_selection_reproducible(env):
    base, old, answers = env
    picks = []
    for name, seed in (("a", 1), ("b", 1), ("c", 2)):
        G.build_sheet(answers, old, base / name, seed=seed)
        k = json.loads((base / name / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
        picks.append({(v["id"], v["config"]) for v in k.values() if v["source"] == "decoy"})
    assert picks[0] == picks[1] != picks[2]


def test_extra_exclusion_respected(env):
    base, old, answers = env
    ban = [f"{q}/{c}" for q, c in list(G.old_scores(old))[:30] if f"{q}/{c}" not in G.DECOY_EXCLUDED]
    G.build_sheet(answers, old, base / "x", extra_exclude=ban)
    key = json.loads((base / "x" / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
    used = {f"{k['id']}/{k['config']}" for k in key.values() if k["source"] == "decoy"}
    assert not used & set(ban)


def test_refuses_output_under_runs_and_overwrite(env, monkeypatch):
    base, old, answers = env
    # Point ROOT at a temp tree so a broken guard could never write into the real runs/.
    monkeypatch.setattr(G, "ROOT", base / "fake_experiment")
    target = G.ROOT / "runs" / "some_new_run"
    with pytest.raises(ValueError, match="runs/"):
        G.build_sheet(answers, old, target)
    assert not target.exists()
    monkeypatch.undo()
    out, _ = build(env)
    with pytest.raises(ValueError, match="already exist"):
        G.build_sheet(answers, old, out)


def test_incomplete_new_answers_refused(env):
    base, old, _ = env
    bad = make_new_answers(base, drop=("Q01", "B0"))
    with pytest.raises(ValueError, match="cover every"):
        G.build_sheet(bad, old, base / "z")


def test_old_run_is_not_modified(env):
    base, old, answers = env
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in old.iterdir()}
    out, _ = build(env)
    fill(out, lambda n, k, c: "1")
    G.score(out, old)
    assert before == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in old.iterdir()}


def test_log_template_and_events(env):
    out, _ = build(env)
    read = lambda: [json.loads(x) for x in (out / "grading_log.jsonl").read_text(encoding="utf-8").splitlines()]
    lines = read()
    assert [x["event"] for x in lines] == ["template", "template"]
    assert all(x["ts_sent"] is None and x["ts_received"] is None for x in lines)
    G.log_event(out, "G1", "sent", ts="2026-12-17T09:00:00+07:00", channel="mail")
    G.log_event(out, "G1", "received")
    lines = read()
    assert [x["event"] for x in lines[2:]] == ["sent", "received"]
    assert lines[2]["ts"] == "2026-12-17T09:00:00+07:00" and lines[3]["ts"]
    with pytest.raises(ValueError, match="code"):
        G.log_event(out, "Nguyen Van A", "sent")
    with pytest.raises(ValueError, match="sent"):
        G.log_event(out, "G1", "done")
    with pytest.raises(ValueError):
        G.log_event(out, "G2", "sent", ts="yesterday")


# ── score ────────────────────────────────────────────────────────────────────

def test_kappa_values_known_in_advance(env):
    out, _ = build(env)
    # G1 reproduces old grader 1 on decoys, G2 old grader 2; on new rows both give 2 for B3, else 1.
    fill(out, lambda n, k, c: str(k["old_scores"][n - 1]) if k["source"] == "decoy"
         else ("2" if k["config"] == "B3" else "1"))
    rep = G.score(out, env[1])
    assert rep["status"] == "final"
    d = rep["decoy_kappa_new_vs_old"]
    assert d["G1_vs_old_grader_1"]["kappa"] == 1.0 and d["G2_vs_old_grader_2"]["kappa"] == 1.0
    assert d["G1_vs_old_grader_1"]["mean_new_minus_old"] == 0.0
    assert rep["kappa_between_graders"]["new_rows"]["agreement"] == 1.0
    key = json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))["rows"]
    dec = [k["old_scores"] for k in key.values() if k["source"] == "decoy"]
    expected = round(M.cohen_kappa([a for a, _ in dec], [b for _, b in dec]), 4)
    assert rep["kappa_between_graders"]["decoy_rows"]["kappa"] == expected


def test_kappa_between_graders_detects_disagreement(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: "2" if n == 1 else "0")
    rep = G.score(out, env[1])
    assert rep["kappa_between_graders"]["all_rows"]["agreement"] == 0.0


def test_before_after_tables_and_b3_b1f(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: {"B3": "2", "B1f": "1"}.get(k["config"], "0"))
    rep = G.score(out, env[1])
    assert rep["by_config_before_after"]["B3"]["after_mean"] == 2.0
    assert rep["by_config_before_after"]["B1f"]["after_mean"] == 1.0
    after = rep["b3_minus_b1f"]["after"]
    assert after["diff"] == 1.0 and after["n"] == len(QIDS) and len(after["ci95_cluster"]) == 2
    old = G.old_scores(env[1])
    mean_of = lambda cfg: sum(sum(old[(q, cfg)]) / 2 for q in QIDS) / len(QIDS)
    assert rep["b3_minus_b1f"]["before"]["diff"] == round(mean_of("B3") - mean_of("B1f"), 4)
    sus = rep["suspect_rows_before_after"]
    assert set(sus) == {"misassigned_11", "leak_p0_4", "leak_p1_2"}
    assert sus["misassigned_11"]["n_complete"] == 11 and len(sus["leak_p0_4"]["rows"]) == 4
    assert sus["leak_p1_2"]["mean_after"] == 0.0  # I04/B1 and I04/B2 are scored 0 by the filler above


def test_partial_status_when_grader_leaves_blanks(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: "" if n == 2 else "1")
    rep = G.score(out, env[1])
    assert rep["status"] == "partial" and rep["n_paired_all_graders"] == 0
    assert rep["b3_minus_b1f"]["after"] is None


def test_score_rejects_bad_sheet(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: "3")
    with pytest.raises(ValueError, match="invalid score"):
        G.score(out, env[1])


def test_report_written_with_protocol_and_no_direction_note(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: "1")
    rep = G.score(out, env[1])
    assert (out / "regrade_report.json").exists()
    assert "two generation protocols" in rep["protocol_note"]
    assert "No direction" in rep["b3_minus_b1f"]["note"]


# ── PK11': seed, atomic write, protocol note, list vs danh-sach-dong-nghi-van ───

def _codes(out: Path) -> set[str]:
    return set(json.loads((out / "regrade_key.json").read_text(encoding="utf-8"))["rows"])


def test_default_seed_is_random_and_recorded(env):
    base, old, answers = env
    for n in ("a", "b"):
        G.build_sheet(answers, old, base / n)
    ma, mb = (json.loads((base / n / "regrade_key.json").read_text(encoding="utf-8"))["meta"] for n in "ab")
    assert ma["seed"] != mb["seed"] and ma["seed_source"] == mb["seed_source"] == "random"
    assert _codes(base / "a").isdisjoint(_codes(base / "b"))


def test_explicit_seed_reproduces_decoys_and_codes(env):
    base, old, answers = env
    for n in ("a", "b"):
        G.build_sheet(answers, old, base / n, seed=5)
    assert _codes(base / "a") == _codes(base / "b")
    meta = json.loads((base / "a" / "regrade_key.json").read_text(encoding="utf-8"))["meta"]
    assert meta["seed"] == 5 and meta["seed_source"] == "user"


def test_failure_midway_leaves_no_partial_files(env, monkeypatch):
    base, old, answers = env
    out = base / "fail"
    real = G.os.replace
    calls = []

    def flaky(src, dst):
        calls.append(dst)
        if len(calls) == 3:
            raise OSError("disk full")
        return real(src, dst)

    monkeypatch.setattr(G.os, "replace", flaky)
    with pytest.raises(OSError):
        G.build_sheet(answers, old, out)
    assert list(out.iterdir()) == []
    monkeypatch.undo()
    G.build_sheet(answers, old, out)  # the same directory is usable afterwards
    assert (out / "regrade_key.json").exists()


def test_protocol_note_mentions_test_retest_and_recognisable_decoys(env):
    out, _ = build(env)
    fill(out, lambda n, k, c: "1")
    note = G.score(out, env[1])["protocol_note"]
    assert "test-retest" in note and "recognise" in note


def _parse_ds_rows() -> dict[str, list[str]]:
    ds = Path(__file__).resolve().parents[2] / "docs" / "report" / "danh-sach-dong-nghi-van.md"
    if not ds.exists():
        pytest.skip("danh-sach-dong-nghi-van.md not in this checkout")
    sec, groups = None, {"sai_gan": [], "P0": [], "P1": [], "P2": []}
    for line in ds.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            sec = line[3:].split(".")[0].strip()
            continue
        cells = [c.strip().replace("*", "") for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 3 or not cells[0].isdigit():
            continue
        row = cells[1]
        if not __import__("re").fullmatch(r"[A-Z]\d{2}/B\w+", row):
            continue
        if sec == "2":
            groups["sai_gan"].append(row)
        elif sec == "3":
            groups[cells[-1]].append(row)
    return groups


def test_hardcoded_lists_match_danh_sach_dong_nghi_van():
    g = _parse_ds_rows()
    assert sorted(G.MISASSIGNED) == sorted(g["sai_gan"]) and len(G.MISASSIGNED) == 11
    assert sorted(G.LEAK_P0) == sorted(g["P0"]) and len(G.LEAK_P0) == 4
    assert sorted(G.LEAK_P1) == sorted(g["P1"]) and len(G.LEAK_P1) == 2
    assert sorted(G.LEAK_P2) == sorted(g["P2"]) and len(G.LEAK_P2) == 4


def test_human_report_is_recomputable_and_detects_tampering(tmp_path):
    import shutil
    import reproduce
    run_dir = Path(__file__).resolve().parents[1] / "runs" / "2026-12-15-regen-isolated"
    if not (run_dir / G.HUMAN_SCORES).exists():
        pytest.skip("regen run has no human_scores.csv")
    assert reproduce.check_human(run_dir)[0] == "PASS"
    copy = tmp_path / run_dir.name
    copy.mkdir()
    for name in ("questions.json", G.HUMAN_SCORES, G.HUMAN_REPORT):
        shutil.copy(run_dir / name, copy / name)
    lines = (copy / G.HUMAN_SCORES).read_text(encoding="utf-8").splitlines()
    qid, cfg, g1, g2 = lines[1].split(",")
    lines[1] = ",".join([qid, cfg, "0" if g1 != "0" else "2", g2])
    (copy / G.HUMAN_SCORES).write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert reproduce.check_human(copy)[0] == "FAIL"
