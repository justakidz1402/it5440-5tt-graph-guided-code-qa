"""Experiment configuration (IT5440 - de tai 5TT).

Every run records these values (P3 reporting protocol), so change them here only.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Source-only snapshot of HAFT-Trucking (proprietary, HAFC). The graph lives inside it
# (graphify writes <corpus>/graphify-out/graph.json). EXP_CORPUS_DIR points to a copy
# kept elsewhere, e.g. when the corpus is shipped separately from the package.
CORPUS_DIR = Path(os.getenv("EXP_CORPUS_DIR", ROOT / "corpus" / "code")).resolve()
COMMIT_FILE = ROOT / "corpus" / "COMMIT"         # pinned commit of the snapshot
GRAPH_PATH = CORPUS_DIR / "graphify-out" / "graph.json"
CACHE_DIR = Path(os.getenv("EXP_CACHE_DIR", ROOT / "cache")).resolve()   # embedding cache
# EXP_RESULTS_DIR: write a fresh rerun somewhere else instead of overwriting results/.
RESULTS_DIR = Path(os.getenv("EXP_RESULTS_DIR", ROOT / "results")).resolve()
# EXP_QUESTIONS_PATH: another question set (e.g. examples/oss-demo/questions.json).
QUESTIONS_PATH = Path(os.getenv("EXP_QUESTIONS_PATH", ROOT / "data" / "questions.json")).resolve()

SOURCE_EXTS = {".py", ".ts", ".tsx"}
EXCLUDE_DIRS = {"graphify-out", "__pycache__", "node_modules"}

OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
# Main embedding: qwen3-embedding:0.6b (32k-token window, so symbol units are not
# truncated). bge-m3 was tried and gave lower retrieval scores, so it is not used.
# "mxbai-embed-large" reproduces the earlier runs (512-token window); "voyage-code-3"
# (needs VOYAGE_API_KEY, EXP_EMBED_BACKEND=voyage) is an optional API alternative.
EMBED_MODEL = os.getenv("EXP_EMBED_MODEL", "qwen3-embedding:0.6b")
# "ollama" (default) / "sentence-transformers" (same weights, in-process) / "voyage".
EMBED_BACKEND = os.getenv("EXP_EMBED_BACKEND", "ollama")
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")
CHAT_MODEL = os.getenv("EXP_CHAT_MODEL", "qwen2.5-coder:3b")
JUDGE_MODEL = os.getenv("EXP_JUDGE_MODEL", "llama3.1:8b")   # reference only, never ground truth
# Query prompt (mxbai-style), applied to every Ollama/sentence-transformers model incl.
# qwen3-embedding; documents are embedded raw.
# Not used by the voyage backend, which passes input_type="query" instead.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

CHUNK_LINES = 40          # line-window chunks for B0/B1 (fits mxbai's 512-token window)
CHUNK_OVERLAP = 10
UNIT_MAX_LINES = 80       # cap on a symbol unit's span

TOKEN_BUDGET = 3000       # identical context budget for every configuration
CHARS_PER_TOKEN = 4       # one estimator for every configuration
NUM_CTX = 8192            # Ollama context window; must exceed budget + prompt + answer
TEMPERATURE = 0.0
SEED = 42

# B3 hyper-parameters, fixed a priori (sensitivity reported separately, not tuned).
B3_SEEDS = 5
B3_HOPS = 2
B3_ALPHA = 0.5            # weight of direct semantic similarity
B3_GAMMA = 0.5            # proximity decay per hop
B3_DENSE_POOL = 50        # dense candidates merged with the graph expansion
B3_RELATIONS = {"calls", "indirect_call", "uses", "references", "inherits", "method"}
B3_IMPACT_CALLER_BOOST = False   # opt-in; sensitivity-swept, not the production default
