"""Fill the `{{key}}` number tokens in .docx / .pptx / .md files from the results of one run.

Only numbers are filled (and text that a person wrote into `fill_inputs.json`). A key
with no data keeps its token, so the document honestly shows "waiting". Nothing is
estimated. The key list is `fill_schema.json`.

    # default = dry run: prints key -> value -> files, writes nothing
    python fill_placeholders.py --run runs/2026-12-15-regen-isolated report.docx paper.docx
    # write copies into a folder
    python fill_placeholders.py --run RUN --out DIR  report.docx  paper-en.docx:en  slides.pptx
    # write in place (needs --yes)
    python fill_placeholders.py --run RUN --in-place --yes  notes.md
    # "pending" copies: every regen.* token becomes a fixed "waiting for human re-grading" phrase
    python fill_placeholders.py --pending --run RUN --out DIR  report.docx paper-en.docx:en

Inputs, all optional (a missing file only leaves its keys unfilled):

* run dir:     analysis.json, grading_report.json, fill_inputs.json
* regrade dir (`--regrade-dir`, default `<run>/regrade`): regrade_report.json, and the
  counters `meta.n_new` / `meta.n_decoys` of regrade_key.json (nothing else is read
  from the key file; it is never printed or logged)

`pilot.*` tokens are NOT filled here: `docs/hafc/_build/fill_bien_ban.py` owns them, and
this script refuses any target under `docs/hafc/`.

Refusals (exit code 2, nothing written):

* a regrade/grading report says the run still has ungraded rows (status != final or
  paired < total);
* writing while `--run` is the frozen 05/12 run (its numbers must never go into
  `regen.*`; a dry run on it is allowed only to test the mechanism);
* a target lies under a `runs/` folder, or `--in-place` comes without `--yes`;
* a target (or `--out`) lies under `docs/hafc/` (not a FILL job, see above).

Text keys (`regen.table_note`, `regen.protocol_vs_fix`, `regen.misc.<slug>`) are written by a
person in `fill_inputs.json`. For a `FILE:en` target the English twin is read from
`misc.<key>_en`; when it is missing the token stays (a Vietnamese text is never put in an
English file). `regen.misassigned` / `regen.leak_read` are filled only when
`fill_inputs.json` has `read_confirmed_by_group: true` (a hand reading by an agent is not
enough). `regen.summary_b3_b1f` is built from the numeric keys (value only, the report
writes `B3 − B1f = {{regen.summary_b3_b1f}}`); it never states a direction.

`--pending` (fallback when the human graders are not back in time): every `regen.*` token is
replaced by a fixed phrase, "chờ chấm lại của người (chưa có số)" / "pending re-grading by
human graders (no figure yet)", and `regen.table_note` by a note that the figures come from the
15/12/2026 regeneration run and wait for re-grading. No number is read or written. It writes
copies only (`--out` is required; `--in-place`, a frozen run and `docs/hafc/` are refused),
`fill_log.json` says `"mode": "pending"`, and the exit code is 1 (nothing written) when any
other token would remain. A pending copy is NOT a substitute for the real fill; the
document must say it is waiting.

Per-file locale: `FILE:vi` (decimal comma, default) or `FILE:en` (decimal point).
Negative numbers use U+2212. Values are rounded half up.

Writes `fill_log.json` (keys filled with their source, keys missing with the reason,
unknown tokens, tokens left) in `--out` (in-place: beside the first target, or at
`--log`); basenames only, no absolute paths.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SCHEMA = HERE / "fill_schema.json"
TOKEN_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}")
MINUS = "−"
MISSING = object()
FROZEN_OLD_PREFIX = "2026-12-05"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
DOCX_PARTS = re.compile(r"^word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$")
PPTX_PARTS = re.compile(r"^ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml$")


PENDING_TEXT = {"vi": "chờ chấm lại của người (chưa có số)",
                "en": "pending re-grading by human graders (no figure yet)"}
PENDING_NOTE = {"vi": "số liệu lượt sinh lại 15/12/2026, chờ chấm lại của người",
                "en": "figures from the 15 Dec 2026 regeneration run; pending re-grading by human graders"}


class FillRefused(Exception):
    """The run must not be filled (exit code 2)."""


# ── reading values ───────────────────────────────────────────────────────────

def _walk(obj, segs):
    """Follow `segs`; '*' fans out over the values of a dict/list. Returns MISSING or a
    value (a list of values when a '*' was used)."""
    if not segs:
        return obj
    s, rest = segs[0], segs[1:]
    if s == "*":
        items = list(obj.values()) if isinstance(obj, dict) else list(obj) if isinstance(obj, list) else None
        if items is None:
            return MISSING
        out = [_walk(i, rest) for i in items]
        out = [o for o in out if o is not MISSING and o is not None]
        return out if out else MISSING
    if isinstance(obj, dict):
        return _walk(obj[s], rest) if s in obj else MISSING
    if isinstance(obj, list) and s.isdigit() and int(s) < len(obj):
        return _walk(obj[int(s)], rest)
    return MISSING


def get_path(obj, path: str):
    v = _walk(obj, path.split("."))
    return MISSING if v is None else v


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class Sources:
    """Lazy loader of the JSON inputs; a missing or unreadable file is just None."""

    def __init__(self, run: Path | None, regrade: Path | None, extra: Path | None = None):
        self.run, self.regrade, self.extra = run, regrade, extra
        self._cache: dict[str, object] = {}

    def get(self, name: str, spec: dict):
        if name in self._cache:
            return self._cache[name]
        val = None
        where = spec.get("where")
        try:
            base = {"run": self.run, "regrade": self.regrade}.get(where)
            f = self.extra if (name == "extra" and self.extra is not None) else (
                base / spec["file"] if base is not None else None)
            if f is not None and Path(f).is_file():
                val = json.loads(Path(f).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            val = None
        self._cache[name] = val
        return val


# ── formatting ───────────────────────────────────────────────────────────────

def _dec(x: float, places: int, locale: str) -> str:
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    neg = q < 0
    s = f"{abs(q):.{places}f}"
    if locale == "vi":
        s = s.replace(".", ",")
    return (MINUS if neg else "") + s


def format_value(v, fmt: str, locale: str) -> str | None:
    """Return the text for a raw value, or None when the value is unusable for `fmt`."""
    if fmt == "text":
        return v if isinstance(v, str) and v.strip() else None
    if fmt == "range4":
        vals = v if isinstance(v, list) else [v]
        if not vals or not all(_is_num(x) for x in vals):
            return None
        lo, hi = min(vals), max(vals)
        a, b = _dec(lo, 4, locale), _dec(hi, 4, locale)
        return a if a == b else f"{a}–{b}"
    if not _is_num(v):
        return None
    if fmt == "int":
        return str(int(v)) if float(v).is_integer() else None
    if fmt == "dec1":
        return _dec(v, 1, locale)
    if fmt == "dec3":
        return _dec(v, 3, locale)
    if fmt == "dec4":
        return _dec(v, 4, locale)
    if fmt == "pct1":
        return _dec(v * 100, 1, locale) + "%"
    raise ValueError(f"unknown format {fmt!r}")


# ── resolving keys ───────────────────────────────────────────────────────────

def graded_state(schema: dict, src: Sources) -> tuple[str, str]:
    """('complete'|'partial'|'unknown', reason). 'partial' if any certificate says rows are
    ungraded; 'complete' needs at least one certificate and none saying partial."""
    complete, partial = [], []
    for cert in schema["graded_gate"]["certificates"]:
        doc = src.get(cert["source"], schema["sources"][cert["source"]])
        if not isinstance(doc, dict):
            continue
        status = get_path(doc, cert["status_path"])
        paired, total = get_path(doc, cert["paired_path"]), get_path(doc, cert["total_path"])
        ok = (status == cert["final_value"] and _is_num(paired) and _is_num(total) and paired == total and total > 0)
        (complete if ok else partial).append(f"{cert['source']}: status={status!r}, paired={paired!r}, total={total!r}")
    if partial:
        return "partial", "; ".join(partial)
    if complete:
        return "complete", "; ".join(complete)
    return "unknown", "no regrade_report/grading_report found"


def _alt_value(alt: dict, schema: dict, src: Sources, field: str | None):
    doc = src.get(alt["source"], schema["sources"][alt["source"]])
    if doc is None:
        return MISSING
    if "base" in alt:  # group alternative
        base = get_path(doc, alt["base"])
        if base is MISSING:
            return MISSING
        for k, want in alt.get("expect", {}).items():
            if not isinstance(base, dict) or base.get(k) != want:
                return MISSING
        sub = alt["fields"].get(field)
        return MISSING if sub is None else get_path(base, sub)
    if "sum" in alt:
        parts = [get_path(doc, p) for p in alt["sum"]]
        return MISSING if any(not _is_num(p) for p in parts) else sum(parts)
    if "len_of" in alt:
        v = get_path(doc, alt["len_of"])
        return len(v) if isinstance(v, list) else MISSING
    return get_path(doc, alt["path"])


def _contrast_summary(spec: dict, schema: dict, src: Sources, locale: str) -> str | None:
    """Value text for `regen.summary_b3_b1f`: estimate, 95% CI, Holm p, and one fixed phrase.

    The phrase is "not distinguishable" when the CI contains 0; otherwise it only says the CI
    excludes 0 and that the team writes the conclusion. A direction is never written."""
    cfg = spec["summary"]
    group = schema["groups"][cfg["group"]]
    for alt in group["alternatives"]:
        vals = {f: _alt_value(alt, schema, src, f) for f in ("est", "ci_lo", "ci_hi", "p_holm")}
        est, lo, hi, p = (vals[f] for f in ("est", "ci_lo", "ci_hi", "p_holm"))
        if not (_is_num(est) and _is_num(lo) and _is_num(hi)) or lo > hi:
            continue
        vi = locale == "vi"
        ps = ""
        if _is_num(p):
            small = p < 0.0005
            if vi:
                ps = "; p-Holm " + ("< 0,001" if small else _dec(p, 3, "vi"))
            else:
                ps = "; Holm p " + ("< 0.001" if small else "= " + _dec(p, 3, "en"))
        e, l, h = _dec(est, 3, locale), _dec(lo, 3, locale), _dec(hi, 3, locale)
        ci = f"khoảng tin cậy 95% từ {l} đến {h}" if vi else f"95% CI {l} to {h}"
        if lo <= 0 <= hi:
            tail = "chưa phân biệt được" if vi else "not distinguishable"
        else:
            tail = ("khoảng tin cậy không chứa 0; kết luận do nhóm viết" if vi
                    else "the 95% CI excludes 0; the conclusion is written by the team")
        return f"{e} ({ci}{ps}): {tail}"
    return None


def _require_ok(req: dict, schema: dict, src: Sources) -> bool:
    doc = src.get(req["source"], schema["sources"][req["source"]])
    return isinstance(doc, dict) and get_path(doc, req["path"]) == req["equals"]


def resolve_key(key: str, schema: dict, src: Sources, locale: str, gstate: str):
    """-> (text|None, source label|None, reason). Never invents a value."""
    spec = schema["keys"].get(key)
    if spec is None:
        m = re.fullmatch(r"regen\.misc\.([A-Za-z0-9_\-]+)", key)
        if not m:
            return None, None, "unknown key (not in fill_schema.json)"
        slug = m.group(1)
        if locale == "en" and not slug.endswith("_en"):
            slug += "_en"
        spec = {"format": "text", "needs_graded": True,
                "alternatives": [{"source": "extra", "path": f"misc.{slug}"}]}
    if spec.get("group"):
        group = schema["groups"][spec["group"]]
        alts, needs = group["alternatives"], group.get("needs_graded", False)
    else:
        alts, needs = spec.get("alternatives", []), False
        alts = spec.get("locale_alternatives", {}).get(locale, alts)
    needs = needs or spec.get("needs_graded", False)
    if needs and gstate != "complete":
        return None, None, f"needs graded rows; graded state is {gstate}"
    req = spec.get("require")
    if req and not _require_ok(req, schema, src):
        return None, None, f"needs {req['path']} == {req['equals']!r} in fill_inputs.json"
    if spec.get("summary"):
        text = _contrast_summary(spec, schema, src, locale)
        if text is not None:
            return text, "analysis/regrade_report", ""
        return None, None, "no complete CI for the contrast"
    for alt in alts:
        v = _alt_value(alt, schema, src, spec.get("field"))
        if v is MISSING:
            continue
        text = format_value(v, spec["format"], locale)
        if text is not None:
            return text, alt["source"], ""
    return None, None, "no data in " + ", ".join(sorted({a["source"] for a in alts})) + (
        f" (locale {locale})" if spec.get("locale_alternatives") or locale == "en" else "")


# ── token scan and replace in files ──────────────────────────────────────────

def _lxml():
    try:
        from lxml import etree
    except ImportError as e:  # pragma: no cover
        raise SystemExit("lxml is needed for .docx/.pptx (it is also a dependency of python-docx)") from e
    return etree


def _kind(path: Path) -> str:
    return {".docx": "docx", ".pptx": "pptx"}.get(path.suffix.lower(), "text")


def _xml_parts(zf: zipfile.ZipFile, kind: str):
    rx = DOCX_PARTS if kind == "docx" else PPTX_PARTS
    return [n for n in zf.namelist() if rx.match(n)]


def _para_texts(root, kind: str):
    """Yield (paragraph, [w:t / a:t elements owned by that paragraph])."""
    ns = W_NS if kind == "docx" else A_NS
    P, T = f"{{{ns}}}p", f"{{{ns}}}t"
    for p in root.iter(P):
        ts = []
        for t in p.iter(T):
            q = t.getparent()
            while q is not None and q.tag != P:
                q = q.getparent()
            if q is p:
                ts.append(t)
        if ts:
            yield p, ts


def _replace_in_paragraph(ts, resolved: dict[str, str], counts: dict[str, int]) -> bool:
    texts = [t.text or "" for t in ts]
    full = "".join(texts)
    matches = [m for m in TOKEN_RE.finditer(full) if m.group(1) in resolved]
    if not matches:
        return False
    for m in reversed(matches):
        s, e = m.span()
        pos, first = 0, True
        for i, tx in enumerate(texts):
            lo, hi = pos, pos + len(tx)
            pos = hi
            if hi <= s or lo >= e:
                continue
            a, b = max(s, lo) - lo, min(e, hi) - lo
            texts[i] = tx[:a] + (resolved[m.group(1)] if first else "") + tx[b:]
            first = False
        counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    for t, tx in zip(ts, texts):
        if (t.text or "") != tx:
            t.text = tx
            t.set(XML_SPACE, "preserve")
    return True


def scan_tokens(path: Path) -> dict[str, int]:
    """Tokens in a file with their counts (a token split over runs is still found)."""
    found: dict[str, int] = {}
    kind = _kind(path)
    if kind == "text":
        for m in TOKEN_RE.finditer(path.read_text(encoding="utf-8")):
            found[m.group(1)] = found.get(m.group(1), 0) + 1
        return found
    etree = _lxml()
    with zipfile.ZipFile(path) as zf:
        for name in _xml_parts(zf, kind):
            root = etree.fromstring(zf.read(name))
            for _p, ts in _para_texts(root, kind):
                for m in TOKEN_RE.finditer("".join(t.text or "" for t in ts)):
                    found[m.group(1)] = found.get(m.group(1), 0) + 1
    return found


def fill_file(src_path: Path, dst_path: Path, resolved: dict[str, str]) -> dict[str, int]:
    """Write `dst_path` (atomically) = `src_path` with resolved tokens replaced; return counts."""
    counts: dict[str, int] = {}
    kind = _kind(src_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".fill-", suffix=src_path.suffix, dir=dst_path.parent)
    os.close(fd)
    try:
        if kind == "text":
            text = src_path.read_bytes().decode("utf-8")

            def sub(m):
                k = m.group(1)
                if k in resolved:
                    counts[k] = counts.get(k, 0) + 1
                    return resolved[k]
                return m.group(0)
            Path(tmp).write_bytes(TOKEN_RE.sub(sub, text).encode("utf-8"))
        else:
            etree = _lxml()
            with zipfile.ZipFile(src_path) as zin, zipfile.ZipFile(tmp, "w") as zout:
                parts = set(_xml_parts(zin, kind))
                for info in zin.infolist():
                    data = zin.read(info.filename)
                    if info.filename in parts:
                        root = etree.fromstring(data)
                        changed = False
                        for _p, ts in _para_texts(root, kind):
                            changed |= _replace_in_paragraph(ts, resolved, counts)
                        if changed:
                            data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                    zout.writestr(info, data, compress_type=info.compress_type)
        os.replace(tmp, dst_path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return counts


# ── planning and running ─────────────────────────────────────────────────────

def _under_docs_hafc(path: Path) -> bool:
    parts = [x.lower() for x in path.resolve().parts]
    return any(parts[i] == "docs" and parts[i + 1] == "hafc" for i in range(len(parts) - 1))


def parse_target(spec: str) -> tuple[Path, str]:
    head, sep, tail = spec.rpartition(":")
    if sep and tail in ("vi", "en") and head:
        return Path(head), tail
    return Path(spec), "vi"


def is_frozen_old_run(run: Path | None) -> bool:
    if run is None:
        return False
    if run.resolve().name.startswith(FROZEN_OLD_PREFIX):
        return True
    try:
        rid = json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("run_id", "")
    except (OSError, ValueError):
        return False
    return isinstance(rid, str) and rid.startswith(FROZEN_OLD_PREFIX)


def plan(schema: dict, src: Sources, targets: list[tuple[Path, str]], run: Path | None, write: bool) -> dict:
    """Resolve every key for each locale used by the targets. Raises FillRefused."""
    gstate, greason = graded_state(schema, src)
    old_run = is_frozen_old_run(run)
    if write and old_run:
        raise FillRefused("--run is the frozen 05/12 run; its numbers must not go into regen.* tokens "
                          "(a dry run is allowed to test the mechanism)")
    if gstate == "partial":
        raise FillRefused("the run still has ungraded rows (" + greason + ")")
    tokens_in = {p.name: scan_tokens(p) for p, _loc in targets}
    seen = {k for d in tokens_in.values() for k in d}
    all_keys = set(schema["keys"]) | seen
    locales = {loc for _p, loc in targets} or {"vi"}
    values: dict[str, dict[str, str]] = {loc: {} for loc in locales}
    sources_used: dict[str, str] = {}
    reasons: dict[str, str] = {}
    for key in sorted(all_keys):
        for loc in locales:
            text, source, reason = resolve_key(key, schema, src, loc, gstate)
            if text is None:
                reasons.setdefault(key, reason)
            else:
                values[loc][key] = text
                sources_used[key] = source
    missing = {k: r for k, r in reasons.items() if k not in sources_used}
    unknown = sorted(k for k in seen if k not in schema["keys"] and not k.startswith("regen.misc."))
    return {"values": values, "sources": sources_used, "missing": missing, "unknown": unknown,
            "graded_state": gstate, "graded_reason": greason, "old_run": old_run, "tokens_in": tokens_in}


def is_frozen_run(run: Path | None) -> bool:
    """The 05/12 run, or any run whose manifest says `frozen: true`."""
    if run is None:
        return False
    if is_frozen_old_run(run):
        return True
    try:
        return json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("frozen") is True
    except (OSError, ValueError):
        return False


def plan_pending(schema: dict, src: Sources, targets: list[tuple[Path, str]]) -> dict:
    """Like plan(), but every `regen.*` token gets the fixed pending phrase; other keys are
    resolved only if they need no graded rows (e.g. regrade.n_rows)."""
    tokens_in = {p.name: scan_tokens(p) for p, _loc in targets}
    seen = {k for d in tokens_in.values() for k in d}
    locales = {loc for _p, loc in targets} or {"vi"}
    values: dict[str, dict[str, str]] = {loc: {} for loc in locales}
    sources_used: dict[str, str] = {}
    reasons: dict[str, str] = {}
    for key in sorted(seen):
        for loc in locales:
            if key.startswith("regen."):
                values[loc][key] = (PENDING_NOTE if key == "regen.table_note" else PENDING_TEXT)[loc]
                sources_used[key] = "pending"
                continue
            text, source, reason = resolve_key(key, schema, src, loc, "pending")
            if text is None:
                reasons.setdefault(key, reason)
            else:
                values[loc][key] = text
                sources_used[key] = source
    missing = {k: r for k, r in reasons.items() if k not in sources_used}
    unknown = sorted(k for k in seen if k not in schema["keys"] and not k.startswith("regen."))
    return {"values": values, "sources": sources_used, "missing": missing, "unknown": unknown,
            "graded_state": "pending", "graded_reason": "pending mode: no numbers filled",
            "old_run": False, "tokens_in": tokens_in}


def run_cli(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*", help="files to fill; FILE:vi or FILE:en sets the number locale")
    ap.add_argument("--run", type=Path, help="run directory with analysis.json / grading_report.json")
    ap.add_argument("--regrade-dir", type=Path, help="default: <run>/regrade")
    ap.add_argument("--extra", type=Path, help="fill_inputs.json (default: <run>/fill_inputs.json)")
    ap.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    ap.add_argument("--dry-run", action="store_true", help="print only (this is the default)")
    ap.add_argument("--out", type=Path, help="write filled COPIES into this directory")
    ap.add_argument("--in-place", action="store_true", help="overwrite the targets (needs --yes)")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--pending", action="store_true",
                    help="write COPIES (--out) where every regen.* token is the fixed 'waiting for human "
                         "re-grading' phrase; no numbers; needs --run (an unfrozen run) and --out")
    ap.add_argument("--strict", action="store_true", help="exit 1 and write nothing if any token would remain")
    ap.add_argument("--log", type=Path, help="fill_log.json path (default: in --out, or beside the first target)")
    a = ap.parse_args(argv)

    try:
        schema = json.loads(a.schema.read_text(encoding="utf-8"))
        targets = [parse_target(t) for t in a.targets]
        for p, _ in targets:
            if not p.is_file():
                print(f"error: not a file: {p.name}", file=sys.stderr)
                return 1
        if a.out and a.in_place:
            print("error: use either --out or --in-place", file=sys.stderr)
            return 1
        if a.in_place and not a.yes:
            print("REFUSED: --in-place needs --yes", file=sys.stderr)
            return 2
        if any(_under_docs_hafc(d) for d in [p for p, _ in targets] + ([a.out] if a.out else [])):
            raise FillRefused("FILL không dùng cho docs/hafc/ (FILL is not used for docs/hafc/): the pilot.* tokens "
                              "there are filled by docs/hafc/_build/fill_bien_ban.py")
        if a.pending:
            if a.in_place:
                raise FillRefused("--pending writes copies only: use --out, not --in-place")
            if not a.out:
                raise FillRefused("--pending needs --out DIR (it never writes in place)")
            if a.run is None:
                raise FillRefused("--pending needs --run (to refuse a frozen run)")
            if is_frozen_run(a.run):
                raise FillRefused("--pending is refused for a frozen run (frozen 05/12 run or manifest frozen: true)")
        write = bool((a.out or a.in_place) and not a.dry_run)
        if write:
            dests = [p for p, _ in targets] + ([a.out] if a.out else [])
            if any("runs" in {x.lower() for x in d.resolve().parts} for d in dests):
                raise FillRefused("refusing to write under a runs/ folder")
        run = a.run
        regrade = a.regrade_dir or (run / "regrade" if run else None)
        extra = a.extra or (run / "fill_inputs.json" if run else None)
        src = Sources(run, regrade, extra)
        pl = plan_pending(schema, src, targets) if a.pending else plan(schema, src, targets, run, write)
    except FillRefused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2

    if pl["old_run"]:
        print("NOTE: --run is the frozen 05/12 run. Dry run to test the mechanism only; "
              "these numbers must NOT be written into regen.* tokens.")
    print(f"graded state: {pl['graded_state']} ({pl['graded_reason']})")
    locale0 = targets[0][1] if targets else "vi"
    print(f"{'key':34} {'value':>16}  source / reason")
    for key in sorted(set(schema["keys"]) | set(pl["sources"]) | set(pl["missing"])):
        v = pl["values"].get(locale0, {}).get(key)
        print(f"{key:34} {v if v is not None else '(token kept)':>16}  "
              f"{pl['sources'].get(key) or pl['missing'].get(key, '')}")
    if pl["unknown"]:
        print("unknown tokens (left as they are): " + ", ".join(pl["unknown"]))
        if any(k.startswith("pilot.") for k in pl["unknown"]):
            print("note: pilot.* tokens are filled by docs/hafc/_build/fill_bien_ban.py, not by this script")

    remaining: dict[str, list[str]] = {}
    for p, loc in targets:
        left = sorted(k for k in pl["tokens_in"][p.name] if k not in pl["values"][loc])
        if left:
            remaining[p.name] = left
    if a.pending and remaining:
        print("PENDING: tokens other than regen.* would remain, nothing written: "
              + json.dumps(remaining, ensure_ascii=False), file=sys.stderr)
        return 1
    if a.strict and remaining:
        print("STRICT: tokens would remain: " + json.dumps(remaining, ensure_ascii=False), file=sys.stderr)
        return 1

    if not write:
        print("dry run: nothing written" + (f"; tokens left: {json.dumps(remaining, ensure_ascii=False)}" if remaining else ""))
        return 0
    outdir = a.out
    names = [p.name for p, _ in targets]
    if outdir and len(set(names)) != len(names):
        print("error: two targets share a file name", file=sys.stderr)
        return 1
    files_done = {p.name: fill_file(p, (outdir / p.name) if outdir else p, pl["values"][loc]) for p, loc in targets}
    print("written: " + ", ".join(f"{n} ({sum(c.values())} replacements)" for n, c in files_done.items()))
    filled = {}
    for key, src_name in pl["sources"].items():
        where = {n: c[key] for n, c in files_done.items() if key in c}
        if where:
            filled[key] = {"source": src_name, "files": where}
    log = a.log or ((outdir if outdir else targets[0][0].parent) / "fill_log.json")
    log.write_text(json.dumps(
        {"schema_version": 1, "written_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "run": run.resolve().name if run else None, "mode": "pending" if a.pending else ("out" if outdir else "in-place"),
         "graded_state": pl["graded_state"], "filled": filled, "missing": pl["missing"],
         "unknown_tokens": pl["unknown"], "tokens_left": remaining}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"log: {log.name}")
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252; the minus sign is U+2212
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(run_cli())
