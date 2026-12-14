"""The open-source demo (examples/oss-demo) reproduces its expected retrieval results.

B0/B2 need neither the company corpus nor Ollama/Claude; B1/B1f/B3 are skipped
unless Ollama serves the configured embedding model.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[1] / "examples" / "oss-demo"


def _load_demo():
    spec = importlib.util.spec_from_file_location("oss_demo_run", DEMO / "run_demo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


demo = _load_demo()
EXPECTED = json.loads((DEMO / "expected_retrieval_summary.json").read_text(encoding="utf-8"))


def test_demo_inputs_are_present():
    assert (DEMO / "corpus" / "graphify-out" / "graph.json").exists()
    qs = json.loads((DEMO / "questions.json").read_text(encoding="utf-8"))["questions"]
    assert sorted({q["type"] for q in qs}) == ["behavior", "impact", "locate", "trace"]
    assert set(EXPECTED) >= set(demo.OFFLINE)


def test_offline_configs_match_expected(tmp_path):
    summary = demo.run(demo.OFFLINE, tmp_path)
    assert demo.compare(summary, EXPECTED, demo.OFFLINE) == []
    report = (tmp_path / "REPORT.md").read_text(encoding="utf-8")
    assert "**B0** BM25 (chunks) | 0.827" in report
    assert "**B2** Graphify (keyword+BFS) | 0.681" in report


@pytest.mark.skipif(not demo.embedding_available(demo.demo_env(DEMO / "out")),
                    reason="Ollama or the configured embedding model is not reachable")
def test_all_configs_match_expected(tmp_path):
    configs = demo.OFFLINE + demo.DENSE
    summary = demo.run(configs, tmp_path)
    assert demo.compare(summary, EXPECTED, configs) == []
    assert (DEMO / "expected_REPORT.md").read_text(encoding="utf-8").split("\n## ")[2] == \
        (tmp_path / "REPORT.md").read_text(encoding="utf-8").split("\n## ")[2]   # sym_recall by type
