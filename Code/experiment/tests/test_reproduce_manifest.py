"""reproduce.py must ignore manifest fields declared after the run (ERRATA E1)
but still FAIL when measured data (e.g. corpus_commit) is altered."""
import shutil
import json
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reproduce  # noqa: E402

RUN = reproduce.DEFAULT_RUN

OLD = "# R\n\n- Corpus commit: `abc`\n- Models used: answer: claude; judge: claude-judge\n- Token budget: 1\n\n## T\n\nx"


def test_strip_declared_later_makes_model_lines_equal():
    new = OLD.replace("answer: claude;", "answer: claude-sonnet-5 (confirmed by team 2026-12-14);")
    assert reproduce._sections(reproduce.strip_declared_later(OLD)) == \
        reproduce._sections(reproduce.strip_declared_later(new))


def test_other_header_lines_still_compared():
    changed = OLD.replace("`abc`", "`def`")
    assert reproduce._sections(reproduce.strip_declared_later(OLD)) != \
        reproduce._sections(reproduce.strip_declared_later(changed))


@pytest.mark.skipif(not (RUN / "answers.jsonl").exists(), reason="answers.jsonl removed for HAFC confidentiality, see ERRATA.md E11 - this run can no longer FAIL via the report check")
def test_real_run_passes_with_declared_models_and_fails_on_tamper(tmp_path):
    base = [r for r in reproduce.verify(RUN) if r[1] == "FAIL"]
    assert base == []
    copy = tmp_path / RUN.name
    shutil.copytree(RUN, copy)
    man = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    man["corpus_commit"] = "tampered"
    (copy / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    fails = [r for r in reproduce.verify(copy) if r[1] == "FAIL"]
    assert fails, "altering corpus_commit must FAIL"



# ---- round 4 (N3-16): only the answer:/judge: part of "- Models used:" is ignored ----------

NL = "\n"
REAL = NL.join([
    "# R", "",
    "- Corpus commit: `abc`",
    '- Models used: embedding: qwen3-embedding:0.6b (Ollama, digest in "models"); '
    "answer: claude - via subagents; ok; judge: claude-judge",
    "- Ollama digests: qwen3-embedding:0.6b (ac6da0dfba84)",
    "- Token budget: 1", "", "## T", "", "x"])


def _cmp(a: str, b: str) -> bool:
    return reproduce._sections(reproduce.strip_declared_later(a)) == reproduce._sections(reproduce.strip_declared_later(b))


def test_renamed_embedding_in_models_used_line_is_a_difference():
    assert not _cmp(REAL, REAL.replace("embedding: qwen3-embedding:0.6b", "embedding: mxbai-embed-large"))


def test_changed_answer_or_judge_part_is_ignored_even_with_semicolons_inside():
    new = REAL.replace("answer: claude - via subagents; ok;", "answer: claude-sonnet-5-5 (confirmed 2026-12-14; x);") \
              .replace("judge: claude-judge", "judge: claude-opus-5-5 (confirmed)")
    assert new != REAL and _cmp(REAL, new)


def test_ollama_digests_line_is_still_compared():
    assert not _cmp(REAL, REAL.replace("ac6da0dfba84", "000000000000"))


def test_old_format_models_line_without_answer_part_is_compared_whole():
    a = "- Models used: embedding: x" + NL
    assert not _cmp(a, a.replace("x", "y"))
    assert _cmp(a, a)


def test_marker_is_visible_and_line_endings_are_normalised():
    out = reproduce.strip_declared_later(REAL.replace(NL, "\r\n"))
    assert reproduce.DECLARED_LATER_MARKER in out and "\r" not in out
    assert "embedding: qwen3-embedding:0.6b" in out


@pytest.mark.skipif(not (RUN / "answers.jsonl").exists(), reason="answers.jsonl removed for HAFC confidentiality, see ERRATA.md E11 - this run can no longer FAIL via the report check")
def test_real_run_fails_when_embedding_name_in_manifest_is_changed(tmp_path):
    copy = tmp_path / RUN.name
    shutil.copytree(RUN, copy)
    orig = json.loads((RUN / "manifest.json").read_text(encoding="utf-8"))
    man = json.loads(json.dumps(orig))
    man["models_used"]["embedding"] = "some-other-embedding"
    (copy / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    assert [r for r in reproduce.verify(copy) if r[1] == "FAIL"], "renaming the embedding model must FAIL"
    man = json.loads(json.dumps(orig))
    man["models_used"]["answer"] = "claude-anything-declared-later"
    (copy / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    assert [r for r in reproduce.verify(copy) if r[1] == "FAIL"] == [], "answer/judge wording must stay ignored"
