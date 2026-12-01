"""Experiment configuration (IT5440 - de tai 5TT).

Every run records these values (P3 reporting protocol), so change them here only.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS_DIR = ROOT / "corpus" / "code"          # source-only snapshot of HAFT-Trucking
COMMIT_FILE = ROOT / "corpus" / "COMMIT"         # pinned commit of the snapshot
GRAPH_PATH = CORPUS_DIR / "graphify-out" / "graph.json"
CACHE_DIR = ROOT / "cache"
RESULTS_DIR = ROOT / "results"
QUESTIONS_PATH = ROOT / "data" / "questions.json"

SOURCE_EXTS = {".py", ".ts", ".tsx"}
EXCLUDE_DIRS = {"graphify-out", "__pycache__", "node_modules"}

OLLAMA_URL = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
# bge-m3: stronger retrieval benchmark than mxbai-embed-large and an 8192-token
# window (vs. mxbai's 512), so symbol units no longer get truncated. Switch to
# "voyage-code-3" (needs VOYAGE_API_KEY) for Anthropic's recommended embedding
# partner instead; "mxbai-embed-large" reproduces the original pilot run.
EMBED_MODEL = os.getenv("EXP_EMBED_MODEL", "qwen3-embedding:0.6b")
# "ollama" (default) / "sentence-transformers" (same weights, in-process) / "voyage".
EMBED_BACKEND = os.getenv("EXP_EMBED_BACKEND", "ollama")
VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")
CHAT_MODEL = os.getenv("EXP_CHAT_MODEL", "qwen2.5-coder:3b")
JUDGE_MODEL = os.getenv("EXP_JUDGE_MODEL", "llama3.1:8b")   # reference only, never ground truth
# mxbai-embed-large/bge-m3 retrieval prompt for queries (documents embedded raw).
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
