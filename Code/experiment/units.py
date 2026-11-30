"""Evidence units shared by every configuration.

Two granularities over the same pinned corpus:
  * Chunk  - fixed line windows (classic RAG; used by B0 and B1)
  * Symbol - one function / method / class, taken from the Graphify graph and
             bounded with Python's ast (exact) or the next symbol start (TS)

Gold answers are symbol keys ``relpath::Qualified.name``; a chunk "covers" a
symbol when it contains the symbol's first line.
"""
from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import config as C


@dataclass
class Unit:
    uid: str                 # graph node id (symbol) or "file#Lstart" (chunk)
    file: str                # path relative to CORPUS_DIR, forward slashes
    start: int               # 1-based, inclusive
    end: int                 # inclusive
    text: str
    kind: str                # "symbol" | "chunk"
    key: str = ""            # symbol key relpath::Qual (symbols only)
    covers: set[str] = field(default_factory=set)   # symbol keys whose first line is inside

    def header(self) -> str:
        return f"# {self.file} L{self.start}-{self.end}"

    def render(self) -> str:
        return f"{self.header()}\n{self.text}"


def _rel(source_file: str) -> str:
    p = source_file.replace("\\", "/")
    return p[len("code/"):] if p.startswith("code/") else p


def iter_source_files(root: Path = C.CORPUS_DIR) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in C.SOURCE_EXTS and not (set(p.relative_to(root).parts) & C.EXCLUDE_DIRS):
            out.append(p)
    return out


@lru_cache(maxsize=None)
def file_lines(rel: str) -> tuple[str, ...]:
    return tuple((C.CORPUS_DIR / rel).read_text(encoding="utf-8", errors="replace").splitlines())


@lru_cache(maxsize=None)
def _py_spans(rel: str) -> dict[int, tuple[int, str]]:
    """lineno -> (end_lineno, qualified name) for every def/class in a Python file."""
    try:
        tree = ast.parse("\n".join(file_lines(rel)))
    except SyntaxError:
        return {}
    spans: dict[int, tuple[int, str]] = {}

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                q = f"{prefix}{child.name}"
                first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                spans[child.lineno] = (child.end_lineno or child.lineno, q)
                spans.setdefault(first, (child.end_lineno or child.lineno, q))
                visit(child, q + ".")
            else:   # defs nested in if/try/with/for blocks keep the enclosing prefix
                visit(child, prefix)
    visit(tree, "")
    return spans


def _bare(label: str) -> str:
    s = label.strip()
    if s.startswith("."):
        s = s[1:]
    return s[:-2] if s.endswith("()") else s


@lru_cache(maxsize=1)
def load_graph_json() -> dict:
    return json.loads(C.GRAPH_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def symbol_units() -> tuple[Unit, ...]:
    g = load_graph_json()
    links = g.get("links") or g.get("edges") or []
    parent_of: dict[str, str] = {}
    for e in links:
        if e.get("relation") == "method":
            parent_of[e["target"]] = e["source"]
    by_id = {n["id"]: n for n in g["nodes"]}

    raw = []
    for n in g["nodes"]:
        loc = n.get("source_location") or ""
        if not n.get("_callable") or not loc.startswith("L") or n.get("file_type") != "code":
            continue
        rel = _rel(n.get("source_file", ""))
        if Path(rel).suffix not in C.SOURCE_EXTS or not (C.CORPUS_DIR / rel).exists():
            continue
        try:
            start = int(loc[1:].split("-")[0])
        except ValueError:
            continue
        raw.append((rel, start, n))

    starts_by_file: dict[str, list[int]] = {}
    for rel, start, _ in raw:
        starts_by_file.setdefault(rel, []).append(start)
    for v in starts_by_file.values():
        v.sort()

    units = []
    for rel, start, n in raw:
        lines = file_lines(rel)
        qual = None
        if rel.endswith(".py"):
            span = _py_spans(rel).get(start)
            if span:
                end, qual = span
            else:
                end = start
        else:
            later = [s for s in starts_by_file[rel] if s > start]
            end = (later[0] - 1) if later else len(lines)
        if qual is None:
            name = _bare(n.get("label", n["id"]))
            parent = parent_of.get(n["id"])
            if parent and parent in by_id:
                name = f"{_bare(by_id[parent].get('label', ''))}.{name}"
            qual = name
        end = max(start, min(end, start + C.UNIT_MAX_LINES - 1, len(lines)))
        text = "\n".join(lines[start - 1:end])
        key = f"{rel}::{qual}"
        units.append(Unit(uid=n["id"], file=rel, start=start, end=end, text=text,
                          kind="symbol", key=key, covers={key}))
    units.sort(key=lambda u: (u.file, u.start, u.uid))
    return tuple(units)


@lru_cache(maxsize=1)
def symbol_index() -> dict[str, Unit]:
    return {u.uid: u for u in symbol_units()}


@lru_cache(maxsize=1)
def symbol_keys() -> dict[str, list[Unit]]:
    out: dict[str, list[Unit]] = {}
    for u in symbol_units():
        out.setdefault(u.key, []).append(u)
    return out


@lru_cache(maxsize=1)
def chunk_units() -> tuple[Unit, ...]:
    starts: dict[str, list[tuple[int, str]]] = {}
    for u in symbol_units():
        starts.setdefault(u.file, []).append((u.start, u.key))
    chunks = []
    step = C.CHUNK_LINES - C.CHUNK_OVERLAP
    for p in iter_source_files():
        rel = p.relative_to(C.CORPUS_DIR).as_posix()
        lines = file_lines(rel)
        i = 0
        while i < len(lines):
            end = min(i + C.CHUNK_LINES, len(lines))
            text = "\n".join(lines[i:end])
            if text.strip():
                covers = {k for s, k in starts.get(rel, []) if i + 1 <= s <= end}
                chunks.append(Unit(uid=f"{rel}#L{i + 1}", file=rel, start=i + 1, end=end,
                                   text=text, kind="chunk", covers=covers))
            if end == len(lines):
                break
            i += step
    return tuple(chunks)


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // C.CHARS_PER_TOKEN)


def pack(units: list[Unit], budget: int = C.TOKEN_BUDGET) -> list[Unit]:
    """Greedy, rank-ordered packing under one shared token budget.

    Units are taken in rank order; a unit that does not fit is skipped (a later,
    smaller one may still fit); a unit whose lines are all already packed is
    not packed twice.
    """
    packed: list[Unit] = []
    used = 0
    seen_lines: dict[str, set[int]] = {}
    for u in units:
        span = set(range(u.start, u.end + 1))
        if span <= seen_lines.get(u.file, set()):
            continue
        cost = estimate_tokens(u.render()) + 2
        if used + cost > budget:
            continue
        packed.append(u)
        used += cost
        seen_lines.setdefault(u.file, set()).update(span)
    return packed


def render_context(units: list[Unit]) -> str:
    return "\n\n---\n\n".join(u.render() for u in units)
