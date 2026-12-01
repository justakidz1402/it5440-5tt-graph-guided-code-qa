"""The five retrieval configurations compared in the study.

Every retriever returns a ranked list of Units; the runner packs that list
under the same token budget, so configurations differ only in *which* code
they select and in what order.

  B0  BM25 over line chunks                       (lexical baseline)
  B1  dense embeddings over line chunks           (classic code RAG)
  B1f dense embeddings over symbol units          (ablation: granularity only)
  B2  Graphify as shipped: keyword seeds + BFS    (structure only)
  B3  dense seeds + Graphify expansion + proximity re-rank (proposed)
"""
from __future__ import annotations

import hashlib
import re
from functools import lru_cache

import numpy as np
import requests
from rank_bm25 import BM25Okapi

import config as C
import units as U

# ── embeddings ────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _st_model():
    from sentence_transformers import SentenceTransformer
    import torch
    model = SentenceTransformer(C.EMBED_MODEL, device="cpu", model_kwargs={"torch_dtype": torch.float32})
    model.max_seq_length = 512          # same window as Ollama's truncate=True
    return model


@lru_cache(maxsize=1)
def _voyage_client():
    import voyageai
    if not C.VOYAGE_API_KEY:
        raise RuntimeError("EXP_EMBED_BACKEND=voyage requires VOYAGE_API_KEY")
    return voyageai.Client(api_key=C.VOYAGE_API_KEY)


def _embed_batch(texts: list[str], input_type: str = "document") -> np.ndarray:
    if C.EMBED_BACKEND == "voyage":
        r = _voyage_client().embed(texts, model=C.EMBED_MODEL, input_type=input_type)
        return np.asarray(r.embeddings, dtype=np.float32)
    if C.EMBED_BACKEND == "sentence-transformers":
        return np.asarray(_st_model().encode(texts, batch_size=len(texts)), dtype=np.float32)
    r = requests.post(f"{C.OLLAMA_URL}/api/embed",
                      json={"model": C.EMBED_MODEL, "input": texts, "truncate": True},
                      timeout=600)
    r.raise_for_status()
    return np.asarray(r.json()["embeddings"], dtype=np.float32)


def _normalise(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n == 0, 1.0, n)


def embed_texts(texts: list[str], batch: int = 32, input_type: str = "document") -> np.ndarray:
    return _normalise(np.vstack([_embed_batch(texts[i:i + batch], input_type)
                                  for i in range(0, len(texts), batch)]))


def _cached_matrix(name: str, items: tuple[U.Unit, ...]) -> np.ndarray:
    digest = hashlib.sha256(("\x00".join(u.render() for u in items) + C.EMBED_MODEL).encode()).hexdigest()[:16]
    path = C.CACHE_DIR / f"emb_{name}_{digest}.npy"
    if path.exists():
        return np.load(path)
    C.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mat = embed_texts([u.render() for u in items])
    np.save(path, mat)
    return mat


@lru_cache(maxsize=1)
def chunk_matrix() -> np.ndarray:
    return _cached_matrix("chunks", U.chunk_units())


@lru_cache(maxsize=1)
def symbol_matrix() -> np.ndarray:
    return _cached_matrix("symbols", U.symbol_units())


@lru_cache(maxsize=512)
def query_vector(question: str) -> np.ndarray:
    if C.EMBED_BACKEND == "voyage":
        return embed_texts([question], input_type="query")[0]
    return embed_texts([C.QUERY_PREFIX + question])[0]


# ── B0: BM25 ──────────────────────────────────────────────────────────────────

_SPLIT = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|\d+")


def code_tokens(text: str) -> list[str]:
    """Identifier-aware tokens: snake_case and camelCase are split, lower-cased."""
    out = []
    for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        parts = [p.lower() for p in _SPLIT.findall(word)]
        out.extend(parts)
        if len(parts) > 1:
            out.append(word.lower())
    return out


@lru_cache(maxsize=1)
def _bm25() -> BM25Okapi:
    return BM25Okapi([code_tokens(u.text + " " + u.file) for u in U.chunk_units()])


def b0_bm25(question: str, k: int = 100) -> list[U.Unit]:
    scores = _bm25().get_scores(code_tokens(question))
    order = np.argsort(-scores, kind="stable")[:k]
    chunks = U.chunk_units()
    return [chunks[i] for i in order if scores[i] > 0]


# ── B1 / B1f: dense ──────────────────────────────────────────────────────────

def _dense(question: str, items: tuple[U.Unit, ...], mat: np.ndarray, k: int) -> list[tuple[U.Unit, float]]:
    sims = mat @ query_vector(question)
    order = np.argsort(-sims, kind="stable")[:k]
    return [(items[i], float(sims[i])) for i in order]


def b1_dense_chunks(question: str, k: int = 100) -> list[U.Unit]:
    return [u for u, _ in _dense(question, U.chunk_units(), chunk_matrix(), k)]


def b1f_dense_symbols(question: str, k: int = 100) -> list[U.Unit]:
    return [u for u, _ in _dense(question, U.symbol_units(), symbol_matrix(), k)]


# ── Graphify graph ────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def graph():
    from graphify.serve import _load_graph
    return _load_graph(str(C.GRAPH_PATH))


def _to_symbols(node_ids: list[str]) -> list[U.Unit]:
    idx = U.symbol_index()
    out, seen = [], set()
    for nid in node_ids:
        u = idx.get(nid)
        if u is not None and nid not in seen:
            seen.add(nid)
            out.append(u)
    return out


def _hops(G, seeds, within=None) -> dict[str, int]:
    def adj(n):
        if G.is_directed():
            yield from G.successors(n)
            yield from G.predecessors(n)
        else:
            yield from G.neighbors(n)
    dist = {s: 0 for s in seeds if s in G}
    frontier, hop = list(dist), 0
    while frontier:
        hop += 1
        nxt = []
        for n in frontier:
            for nb in adj(n):
                if (within is None or nb in within) and nb not in dist:
                    dist[nb] = hop
                    nxt.append(nb)
        frontier = nxt
    return dist


def _caller_hops(D, seeds, within=None) -> dict[str, int]:
    """Hop distance moving only backward along edges of directed graph D
    (via predecessors) -- who (transitively) calls each seed. Same shape as
    _hops(), restricted to one direction; used to boost impact-style questions."""
    dist = {s: 0 for s in seeds if s in D}
    frontier, hop = list(dist), 0
    while frontier:
        hop += 1
        nxt = []
        for n in frontier:
            for nb in D.predecessors(n):
                if (within is None or nb in within) and nb not in dist:
                    dist[nb] = hop
                    nxt.append(nb)
        frontier = nxt
    return dist


def graphify_ranked_nodes(question: str, depth: int = 3) -> list[str]:
    """Graphify's own `query` pipeline (serve._query_graph_text), returning the
    node order it would render instead of the rendered text."""
    from graphify import serve as S
    G = graph()
    terms = S._query_terms(question)
    if not terms:
        return []
    qs = S._score_query(G, terms, collect_per_term_seeds=True, path_weight=S._query_path_weight(terms))
    best = qs.best_seed_by_term
    intent = {t for t in best if t in S._RELATIONAL_INTENT_TERMS}
    if intent and any(t not in S._RELATIONAL_INTENT_TERMS for t in terms):
        best = {t: n for t, n in best.items() if t not in intent}
    seeds = S._pick_seeds(qs.ranked, G=G, best_seed_by_term=best, term_order=qs.term_order)
    if not seeds:
        return []
    filters, _ = S._resolve_context_filters(question, None)
    tg = S._filter_graph_by_context(S._traversal_view(G), filters)
    nodes, _edges = S._bfs(tg, seeds, depth)
    scores = {nid: sc for sc, nid in qs.ranked}
    dist = _hops(tg, seeds, nodes)
    # Same file-first ordering as serve._subgraph_to_text(scores=...).
    file_best: dict[str, float] = {}
    for n in nodes:
        sc = scores.get(n, 0.0)
        if sc > 0:
            f = str(tg.nodes[n].get("source_file") or "")
            file_best[f] = max(file_best.get(f, 0.0), sc)
    file_rank = {f: i for i, (f, _) in enumerate(sorted(file_best.items(), key=lambda kv: (-kv[1], kv[0])))}
    unranked = len(file_rank)

    def order(n):
        f = str(tg.nodes[n].get("source_file") or "")
        sc = scores.get(n, 0.0)
        return (file_rank.get(f, unranked) if sc > 0 else unranked, -sc, dist.get(n, 1 << 30), -tg.degree(n), str(n))

    seed_hits = sorted([s for s in seeds if s in nodes], key=order)
    return seed_hits + sorted(set(nodes) - set(seeds), key=order)


def b2_graphify(question: str) -> list[U.Unit]:
    return _to_symbols(graphify_ranked_nodes(question))


_IMPACT_KEYWORDS = re.compile(r"\baffected\b|\bbreak(?:s)?\b|must be updated", re.I)


def _is_impact_intent(question: str) -> bool:
    """Text-only heuristic for "blast radius" questions (no oracle label --
    a real system never sees the dataset's `type` field). Checked against
    the 80-question pilot set: 20/20 impact questions match, 0 false
    positives on the other 60."""
    ql = question.strip().lower()
    starts_if_which = ql.startswith("if ") and "which" in ql
    return starts_if_which or bool(_IMPACT_KEYWORDS.search(question))


# ── B3: dense seeds + graph proximity ────────────────────────────────────────

@lru_cache(maxsize=1)
def _relation_view():
    """Undirected view restricted to code-level relations (no file/import hubs)."""
    import networkx as nx
    G = graph()
    H = nx.Graph()
    H.add_nodes_from(G.nodes(data=True))
    for a, b, d in G.edges(data=True):
        if d.get("relation") in C.B3_RELATIONS:
            H.add_edge(a, b)
    return H


@lru_cache(maxsize=1)
def _relation_digraph():
    """Same relation filter as _relation_view(), but keeps call direction."""
    import networkx as nx
    G = graph()
    D = nx.DiGraph()
    D.add_nodes_from(G.nodes(data=True))
    for a, b, d in G.edges(data=True):
        if d.get("relation") in C.B3_RELATIONS:
            D.add_edge(a, b)
    return D


def b3_hybrid(question: str, *, seeds: int = C.B3_SEEDS, hops: int = C.B3_HOPS,
              alpha: float = C.B3_ALPHA, gamma: float = C.B3_GAMMA,
              pool: int = C.B3_DENSE_POOL,
              impact_caller_boost: bool = C.B3_IMPACT_CALLER_BOOST) -> list[U.Unit]:
    from graphify.serve import _bfs
    items = U.symbol_units()
    sims_all = symbol_matrix() @ query_vector(question)
    sim = {items[i].uid: float(sims_all[i]) for i in range(len(items))}
    order = np.argsort(-sims_all, kind="stable")
    seed_ids = [items[i].uid for i in order[:seeds]]
    H = _relation_view()
    reach, _ = _bfs(H, [s for s in seed_ids if s in H], hops)
    candidates = set(reach) | {items[i].uid for i in order[:pool]}
    impact = impact_caller_boost and _is_impact_intent(question)
    D = _relation_digraph() if impact else None
    # proximity: best seed relevance decayed by graph distance to that seed.
    # For impact-style questions, a node on a pure-caller chain from the seed
    # is treated as one hop closer (never farther) before decaying.
    prox: dict[str, float] = {}
    for s in seed_ids:
        caller = _caller_hops(D, [s], reach) if impact else {}
        for n, h in _hops(H, [s], reach).items():
            if n in caller:
                h = max(0, h - 1)
            prox[n] = max(prox.get(n, 0.0), sim[s] * gamma ** h)
    scored = []
    for n in candidates:
        if n not in sim:
            continue
        scored.append((alpha * sim[n] + (1 - alpha) * prox.get(n, 0.0), n))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return _to_symbols([n for _, n in scored])


CONFIGS = {
    "B0": b0_bm25,
    "B1": b1_dense_chunks,
    "B1f": b1f_dense_symbols,
    "B2": b2_graphify,
    "B3": b3_hybrid,
}
