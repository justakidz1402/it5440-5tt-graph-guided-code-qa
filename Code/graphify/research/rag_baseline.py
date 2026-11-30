"""
RAG Vector Baseline for IT5440 research.

Pipeline:
  1. Chunk source files from corpus_dir
  2. Embed each chunk with mxbai-embed-large via Ollama
  3. Store in FAISS flat index
  4. For each question: embed → cosine search → top-k chunks → answer with qwen2.5-coder:3b

Usage:
  # Build index (run once)
  python rag_baseline.py build

  # Answer questions from qa_dataset.json
  python rag_baseline.py eval

  # Single question
  python rag_baseline.py ask "What does cluster() return?"
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path
from typing import NamedTuple

import faiss
import numpy as np
import requests

# ── Config ──────────────────────────────────────────────────────────────────
OLLAMA_URL       = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
EMBED_MODEL      = "mxbai-embed-large"
CHAT_MODEL       = "qwen2.5-coder:3b"
CORPUS_DIR       = Path(__file__).parent.parent  # graphify/ root
INDEX_PATH       = Path(__file__).parent / "rag_index.faiss"
CHUNKS_PATH      = Path(__file__).parent / "rag_chunks.json"
QA_PATH          = Path(__file__).parent / "qa_dataset.json"
RESULTS_PATH     = Path(__file__).parent / "rag_results.json"

CHUNK_SIZE       = 60    # lines per chunk
CHUNK_OVERLAP    = 10    # overlapping lines between chunks
TOP_K            = 5     # chunks retrieved per query
EMBED_DIM        = 1024  # mxbai-embed-large output dimension

# Only index Python source files in graphify/ package
INCLUDE_EXTS     = {".py", ".md"}
EXCLUDE_DIRS     = {"__pycache__", ".git", "graphify-out", "ollama",
                    "research", "tests", ".venv", "node_modules"}

# ── Helpers ──────────────────────────────────────────────────────────────────

class Chunk(NamedTuple):
    file:  str   # relative path
    start: int   # start line (1-indexed)
    end:   int   # end line (inclusive)
    text:  str   # chunk content


def _collect_files(root: Path) -> list[Path]:
    files = []
    for p in root.rglob("*"):
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.suffix in INCLUDE_EXTS and p.is_file():
            files.append(p)
    return sorted(files)


def _chunk_file(path: Path, root: Path) -> list[Chunk]:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return []
    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP
    i = 0
    while i < len(lines):
        end = min(i + CHUNK_SIZE, len(lines))
        text = "\n".join(lines[i:end])
        if text.strip():
            chunks.append(Chunk(
                file=str(path.relative_to(root)),
                start=i + 1,
                end=end,
                text=text,
            ))
        i += step
    return chunks


def _embed(texts: list[str]) -> np.ndarray:
    """Embed a list of texts via Ollama. Returns (N, EMBED_DIM) float32 array."""
    vecs = []
    for text in texts:
        resp = requests.post(
            f"{OLLAMA_URL}/api/embed",
            json={"model": EMBED_MODEL, "input": text},
            timeout=60,
        )
        resp.raise_for_status()
        vec = resp.json()["embeddings"][0]
        vecs.append(vec)
    return np.array(vecs, dtype=np.float32)


def _cosine_index(dim: int) -> faiss.IndexFlatIP:
    """FAISS inner-product index (cosine after L2-normalisation)."""
    return faiss.IndexFlatIP(dim)


def _normalise(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return vecs / norms


# ── Build ─────────────────────────────────────────────────────────────────────

def build_index() -> None:
    print(f"[build] Collecting files from {CORPUS_DIR} ...")
    files = _collect_files(CORPUS_DIR)
    print(f"[build] {len(files)} files found")

    all_chunks: list[Chunk] = []
    for f in files:
        all_chunks.extend(_chunk_file(f, CORPUS_DIR))
    print(f"[build] {len(all_chunks)} chunks created")

    # Save chunk metadata
    CHUNKS_PATH.write_text(
        json.dumps([c._asdict() for c in all_chunks], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[build] Chunk metadata saved → {CHUNKS_PATH.name}")

    # Embed in batches of 32
    index = _cosine_index(EMBED_DIM)
    batch_size = 32
    total = len(all_chunks)
    for i in range(0, total, batch_size):
        batch = all_chunks[i : i + batch_size]
        texts = [c.text for c in batch]
        t0 = time.time()
        vecs = _embed(texts)
        vecs = _normalise(vecs)
        index.add(vecs)
        elapsed = time.time() - t0
        done = min(i + batch_size, total)
        print(f"[build] embedded {done}/{total}  ({elapsed:.1f}s for batch)")

    faiss.write_index(index, str(INDEX_PATH))
    print(f"[build] FAISS index saved → {INDEX_PATH.name}  ({index.ntotal} vectors)")


# ── Retrieve + Answer ─────────────────────────────────────────────────────────

def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    """Return top-k chunks for a question."""
    if not INDEX_PATH.exists() or not CHUNKS_PATH.exists():
        raise RuntimeError("Index not built. Run: python rag_baseline.py build")

    index  = faiss.read_index(str(INDEX_PATH))
    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))

    q_vec = _embed([question])
    q_vec = _normalise(q_vec)
    scores, ids = index.search(q_vec, k)

    results = []
    for score, idx in zip(scores[0], ids[0]):
        if idx < 0:
            continue
        c = chunks[idx]
        results.append({**c, "score": float(score)})
    return results


def answer(question: str, k: int = TOP_K) -> dict:
    """Retrieve top-k chunks then ask qwen2.5-coder:3b to answer."""
    hits = retrieve(question, k)
    context = "\n\n---\n\n".join(
        f"# {h['file']} L{h['start']}–{h['end']}\n{h['text']}" for h in hits
    )
    prompt = (
        f"You are a code assistant. Answer the question using ONLY the context below.\n"
        f"If the answer is not in the context, say 'Not found in context'.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\nAnswer:"
    )
    resp = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": CHAT_MODEL, "prompt": prompt, "stream": False},
        timeout=120,
    )
    resp.raise_for_status()
    generated = resp.json().get("response", "").strip()
    return {"question": question, "retrieved": hits, "answer": generated}


# ── Eval ──────────────────────────────────────────────────────────────────────

def eval_dataset() -> None:
    """Run all questions from qa_dataset.json and save results."""
    qa_data = json.loads(QA_PATH.read_text(encoding="utf-8"))
    questions = qa_data["questions"]
    results = []
    total = len(questions)

    for i, q in enumerate(questions, 1):
        qid   = q["id"]
        level = q["level"]
        text  = q["question"]
        gt    = q["answer"]
        kws   = q.get("keywords", [])

        print(f"[eval] {i}/{total}  {qid} ...", end=" ", flush=True)
        t0 = time.time()
        try:
            res = answer(text)
            hits = res["retrieved"]
            generated = res["answer"]

            # Keyword hit: how many ground-truth keywords appear in retrieved chunks
            retrieved_text = " ".join(h["text"] for h in hits).lower()
            kw_hits = sum(1 for kw in kws if kw.lower() in retrieved_text)
            kw_recall = kw_hits / len(kws) if kws else 0.0

            results.append({
                "id": qid, "level": level,
                "question": text, "ground_truth": gt,
                "rag_answer": generated,
                "retrieved_files": [h["file"] for h in hits],
                "retrieved_scores": [h["score"] for h in hits],
                "keyword_recall": round(kw_recall, 3),
                "time_s": round(time.time() - t0, 2),
            })
            print(f"kw_recall={kw_recall:.2f}  ({time.time()-t0:.1f}s)")
        except Exception as e:
            print(f"ERROR: {e}")
            results.append({"id": qid, "level": level, "error": str(e)})

    RESULTS_PATH.write_text(
        json.dumps({"meta": qa_data["meta"], "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    # Summary
    kw_scores = [r["keyword_recall"] for r in results if "keyword_recall" in r]
    for lvl in ["L1", "L2", "L3"]:
        lvl_scores = [r["keyword_recall"] for r in results
                      if r.get("level") == lvl and "keyword_recall" in r]
        if lvl_scores:
            print(f"  {lvl}: keyword_recall avg = {sum(lvl_scores)/len(lvl_scores):.3f}")
    print(f"\nOverall keyword_recall avg = {sum(kw_scores)/len(kw_scores):.3f}")
    print(f"Results saved → {RESULTS_PATH.name}")


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"

    if cmd == "build":
        build_index()

    elif cmd == "eval":
        eval_dataset()

    elif cmd == "ask":
        if len(sys.argv) < 3:
            print("Usage: python rag_baseline.py ask \"your question\"")
            sys.exit(1)
        q = sys.argv[2]
        result = answer(q)
        print("\n── Retrieved chunks ──")
        for h in result["retrieved"]:
            print(f"  {h['file']} L{h['start']}–{h['end']}  score={h['score']:.4f}")
        print("\n── Answer ──")
        print(result["answer"])

    else:
        print(__doc__)
