"""Consistency checker for the group's documents (plan item 2.24).

Scans .md / .docx / .pdf files against the rules in `consistency_rules.json`
(wording that goes beyond the evidence, date/version conventions, canonical numbers)
and prints `file:line:rule-id` for every deviation. Exit code 1 if any remain.

    python check_consistency.py [PATH ...] [--rules FILE] [--root DIR] [--json]
                                [--list-rules] [--no-default-ignore] [--tokens]

* PATH is a file or directory (default: ../docs, ../report, the experiment docs, the skill
  folder .claude/skills and the root README.md).
* .docx is read with `zipfile` (no extra dependency); the "line" is the paragraph number,
  table rows are joined with " | ", heading paragraphs get a "# " prefix. XML entities are
  decoded, so a rule sees ">" and not "&gt;".
* .pptx is read the same way (no python-pptx needed): per slide a "--- slide N ---" marker,
  shapes in document order (title placeholders get "# "), table rows, picture alt text,
  chart titles/series and speaker notes ("[notes] ..."). Text inside pictures is NOT readable:
  slides with pictures are listed as a warning (check them by eye or from a PDF export).
* .py files are scanned only when selected by `code_scan` in the rules file (docstrings and
  comments of e.g. analysis.py); tests are never selected.
* `--tokens` lists unfilled `{{key}}` / `{chờ ...}` placeholders (not deviations).
* .pdf needs one of pypdf / PyPDF2 / fitz / pdfplumber; if none is installed the file is
  skipped with a warning (not an error). Each page's first line (the slide title) gets a
  "# " prefix so heading rules apply; a PDF without a text layer is warned about (scan the
  source .pptx instead). A rule may also set `requires` (context that must be nearby).
* Exemptions: `exemptions` in the rules file (path glob + rule ids or `category:<name>`
  or `*`, a non-empty `reason` is required; optional `requires_file_text: {file, contains}`
  makes the exemption apply only while that file holds the text) and inline markers
  `consistency-ignore: <id[,id]|*> -- <reason>` on the same line or the line above.
* Exception to that: `experiment/runs/<run>/README.md` and `fill_inputs.json` of a run whose
  `manifest.json` has `"frozen": false` (a run still being written) are scanned; once the run is
  frozen (`true`) or the manifest is missing/unreadable they are skipped like the rest of runs/.
* By default `experiment/runs/`, `report/Paper/*.pdf` and `report/Presentation/BaoCaoDot*`
  (frozen evidence) are skipped; see `default_ignore` in the rules file.

Read-only: it never writes to the scanned files.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE / "consistency_rules.json"
DEFAULT_ROOT = HERE.parent
SCAN_EXT = {".md", ".docx", ".pptx", ".pdf"}
# Unfilled placeholders: {{regen.key}} tokens and the older {chờ ...}/{regenerated ...} braces.
TOKEN_RE = re.compile(r"\{\{[^{}\n]{1,80}\}\}|\{(?:chờ|regenerated|pending|TBD)[^{}\n]{0,120}\}", re.IGNORECASE)
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
INLINE_RE = re.compile(r"consistency-ignore:\s*([\w*:,\- ]+?)\s*(?:--(?!>)|—)\s*(\S.*?)\s*(?:-->|$)")
INLINE_ANY_RE = re.compile(r"consistency-ignore:")


class ConfigError(ValueError):
    pass


@dataclass
class Finding:
    path: str
    line: int
    rule: str
    category: str
    text: str
    explain: str

    def as_dict(self):
        return dict(self.__dict__)


# --------------------------------------------------------------------------- config

def load_rules(path: Path = DEFAULT_RULES) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = set()
    for r in cfg.get("rules", []):
        for key in ("id", "category", "explain"):
            if not r.get(key):
                raise ConfigError(f"rule without {key}: {r}")
        if r["id"] in ids:
            raise ConfigError(f"duplicate rule id {r['id']}")
        ids.add(r["id"])
        rtype = r.get("type", "pattern")
        if rtype not in ("pattern", "number"):
            raise ConfigError(f"{r['id']}: unknown type {rtype}")
        if "pattern" not in r and "number" not in r:
            raise ConfigError(f"{r['id']}: needs pattern or number")
        if rtype == "number" and not r.get("allowed"):
            raise ConfigError(f"{r['id']}: number rule needs allowed values")
    for e in cfg.get("exemptions", []):
        if not str(e.get("reason", "")).strip():
            raise ConfigError(f"exemption without reason: {e.get('path')}")
        if not e.get("path") or not e.get("rules"):
            raise ConfigError(f"exemption needs path and rules: {e}")
        req = e.get("requires_file_text")
        if req is not None and not (isinstance(req, dict) and req.get("file") and req.get("contains")):
            raise ConfigError(f"requires_file_text needs file and contains: {e.get('path')}")
    return cfg


def _compile(r: dict) -> dict:
    flags = re.IGNORECASE if r.get("ignore_case") else 0
    c = dict(r)
    c["_re"] = re.compile(r.get("number") or r["pattern"], flags)
    c["_ctx"] = re.compile(r["context"], flags) if r.get("context") else None
    c["_requires"] = re.compile(r["requires"], flags) if r.get("requires") else None
    c["_unless"] = re.compile(r["unless"], re.IGNORECASE) if r.get("unless") else None
    c["_allowed"] = [float(a) for a in r.get("allowed", [])]
    return c


# --------------------------------------------------------------------------- paths

def _posix_rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _match(rel: str, patterns) -> bool:
    for p in patterns:
        if fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel, p.replace("**/", "")):
            return True
    return False


def group_of(rel: str, cfg: dict) -> str:
    for g in cfg.get("groups", []):
        if _match(rel, g["paths"]):
            return g["name"]
    return "other"


_UNFROZEN_RUN_FILES = re.compile(r"(?:^|.*/)runs/([^/]+)/(?:README\.md|fill_inputs\.json)$")


def _unfrozen_run_file(q: Path, rel: str) -> bool:
    """README.md / fill_inputs.json of a run whose manifest says ``"frozen": false`` (still being
    written, so its wording can still be corrected); anything else under runs/ stays frozen."""
    if not _UNFROZEN_RUN_FILES.fullmatch(rel):
        return False
    try:
        return json.loads((q.parent / "manifest.json").read_text(encoding="utf-8")).get("frozen") is False
    except (OSError, ValueError, AttributeError):
        return False


def collect_files(paths, root: Path, cfg: dict, use_default_ignore: bool = True):
    ignore = cfg.get("default_ignore", []) if use_default_ignore else []
    code = cfg.get("code_scan", [])  # .py files whose docstrings/comments are scanned (e.g. analysis.py)
    out = []
    for p in paths:
        p = Path(p)
        cands = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file())
        for q in cands:
            rel = _posix_rel(q, root)
            wanted = (q.suffix.lower() in SCAN_EXT or (q.suffix.lower() == ".py" and _match(rel, code))
                      or (q.suffix.lower() == ".json" and q.name == "fill_inputs.json"))
            if not wanted or q.name.startswith("~$"):
                continue
            if _match(rel, ignore) and not _unfrozen_run_file(q, rel):
                continue
            out.append(q)
    return out


# --------------------------------------------------------------------------- extraction

def _docx_paragraph(p) -> str:
    parts = []
    for el in p.iter():
        if el.tag == W + "t" and el.text:
            parts.append(el.text)
        elif el.tag == W + "tab":
            parts.append("\t")
        elif el.tag in (W + "br", W + "cr"):
            parts.append(" ")
    text = "".join(parts)
    ppr = p.find(W + "pPr")
    if ppr is not None:
        st = ppr.find(W + "pStyle")
        if st is not None and re.match(r"(?i)(heading|title|tiêu)", st.get(W + "val", "")):
            text = "# " + text
    return text


def _docx_blocks(parent):
    for ch in parent:
        if ch.tag == W + "p":
            yield _docx_paragraph(ch)
        elif ch.tag == W + "tbl":
            for tr in ch.iter(W + "tr"):
                cells = []
                for tc in tr.findall(W + "tc"):
                    cells.append(" ".join(_docx_paragraph(p) for p in tc.iter(W + "p")).strip())
                yield " | ".join(cells)
        elif ch.tag in (W + "sdt", W + "sdtContent"):
            yield from _docx_blocks(ch)


def extract_docx(path: Path) -> list[str]:
    lines: list[str] = []
    with zipfile.ZipFile(path) as z:
        for name in ("word/document.xml", "word/footnotes.xml", "word/endnotes.xml"):
            if name in z.namelist():
                root = ET.fromstring(z.read(name))
                body = root.find(W + "body")
                lines.extend(_docx_blocks(body if body is not None else root))
    return lines


A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_TITLE_TYPES = {"title", "ctrTitle"}


def _a_paragraph(p) -> str:
    parts = []
    for el in p.iter():
        if el.tag == A + "t" and el.text:
            parts.append(el.text)
        elif el.tag in (A + "br", A + "cr"):
            parts.append(" ")
    return "".join(parts)


def _is_title_shape(sp) -> bool:
    ph = sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
    return ph is not None and ph.get("type") in _TITLE_TYPES


def _pptx_blocks(parent, pics: list):
    """Yield text lines of a slide/notes tree: shapes in document order, table rows joined with
    ' | ', title placeholders prefixed with '# ', picture alt text as '[alt] ...'."""
    for ch in parent:
        tag = ch.tag
        if tag == P + "sp":
            title = _is_title_shape(ch)
            for p in ch.iter(A + "p"):
                text = _a_paragraph(p)
                if text.strip():
                    yield ("# " if title else "") + text
        elif tag == A + "tbl":
            for tr in ch.iter(A + "tr"):
                yield " | ".join(" ".join(_a_paragraph(p) for p in tc.iter(A + "p")).strip()
                                 for tc in tr.findall(A + "tc"))
        elif tag == P + "pic":
            ext = ch.find(f"{P}spPr/{A}xfrm/{A}ext")
            pics.append(int(ext.get("cx", 0)) * int(ext.get("cy", 0)) if ext is not None else None)
            c = ch.find(f"{P}nvPicPr/{P}cNvPr")
            alt = ((c.get("descr") if c is not None else "") or "").strip()
            if alt and not re.search(r"\.(?:png|jpe?g|gif|svg|emf|wmf|bmp)$", alt, re.IGNORECASE):
                yield "[alt] " + alt
        else:
            yield from _pptx_blocks(ch, pics)


def _chart_lines(xml: bytes):
    root = ET.fromstring(xml)
    for t in root.iter(A + "t"):
        if t.text and t.text.strip():
            yield "[chart] " + t.text.strip()
    for tx in root.iter(C + "tx"):  # series names
        for v in tx.iter(C + "v"):
            if v.text and v.text.strip():
                yield "[chart series] " + v.text.strip()


def _rels(z: zipfile.ZipFile, part: str) -> dict:
    base, name = part.rsplit("/", 1)
    rel = f"{base}/_rels/{name}.rels"
    if rel not in z.namelist():
        return {}
    out = {}
    for r in ET.fromstring(z.read(rel)).findall(PKG_REL + "Relationship"):
        tgt = r.get("Target", "")
        if tgt.startswith("/"):
            tgt = tgt.lstrip("/")
        else:
            segs = base.split("/")
            for s in tgt.split("/"):
                if s == "..":
                    segs.pop()
                elif s != ".":
                    segs.append(s)
            tgt = "/".join(segs)
        out[r.get("Id")] = (r.get("Type", ""), tgt)
    return out


def _slide_parts(z: zipfile.ZipFile) -> list[str]:
    names = z.namelist()
    ordered: list[str] = []
    if "ppt/presentation.xml" in names:
        rels = _rels(z, "ppt/presentation.xml")
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
        for sid in pres.iter(P + "sldId"):
            tgt = rels.get(sid.get(R + "id"), ("", ""))[1]
            if tgt in names:
                ordered.append(tgt)
    if not ordered:  # no usable slide list: fall back to the numbering of the file names
        ordered = sorted((n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                         key=lambda n: int(re.findall(r"\d+", n)[-1]))
    return ordered


def extract_pptx(path: Path, warnings: list[str] | None = None) -> list[str]:
    """Text of a .pptx using zipfile only: for each slide a `--- slide N ---` marker line, its
    shapes (titles get '# '; a slide without a title placeholder gets '# ' on its first text line),
    tables, picture alt text, chart titles/series and speaker notes. Text inside pictures cannot
    be scanned; slides with a picture that is neither a full-slide background (>= 95 % of the
    slide) nor a small logo (< 5 %) are warned about."""
    lines: list[str] = []
    pic_slides: list[int] = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        slide_area = 0
        if "ppt/presentation.xml" in names:
            sz = ET.fromstring(z.read("ppt/presentation.xml")).find(f"{P}sldSz")
            if sz is not None:
                slide_area = int(sz.get("cx", 0)) * int(sz.get("cy", 0))
        for n, part in enumerate(_slide_parts(z), 1):
            lines.append(f"--- slide {n} ---")
            pics: list = []
            root = ET.fromstring(z.read(part))
            tree = root.find(f"{P}cSld/{P}spTree")
            body = list(_pptx_blocks(tree if tree is not None else root, pics))
            if body and not any(t.startswith("# ") for t in body):  # no title placeholder: first text line is the title
                k = next((i for i, t in enumerate(body) if t.strip() and not t.startswith("[") and " | " not in t), None)
                if k is not None:
                    body[k] = "# " + body[k]
            lines.extend(body)
            # full-slide backgrounds and small logos are decoration; chart-sized pictures are not
            if any(a is None or not slide_area or 0.05 * slide_area <= a < 0.95 * slide_area for a in pics):
                pic_slides.append(n)
            for rtype, tgt in _rels(z, part).values():
                if tgt not in names:
                    continue
                if rtype.endswith("/notesSlide"):
                    notes = [t for t in _pptx_blocks(ET.fromstring(z.read(tgt)), [])
                             if not re.fullmatch(r"\d*", t.strip())]
                    lines.extend("[notes] " + t for t in notes)
                elif rtype.endswith("/chart"):
                    lines.extend(_chart_lines(z.read(tgt)))
    if pic_slides and warnings is not None:
        warnings.append(f"{path}: picture(s) on slide(s) {', '.join(map(str, pic_slides))}: "
                        "text inside images is not scanned (check by eye or via a PDF export)")
    return lines


def _pdf_text(path: Path):
    """Return the text of a PDF (pages joined by form feed), or None if no PDF library is available."""
    try:
        import pypdf  # type: ignore
        return "\f".join((pg.extract_text() or "") for pg in pypdf.PdfReader(str(path)).pages)
    except ImportError:
        pass
    try:
        import PyPDF2  # type: ignore
        return "\f".join((pg.extract_text() or "") for pg in PyPDF2.PdfReader(str(path)).pages)
    except ImportError:
        pass
    try:
        import fitz  # type: ignore
        with fitz.open(str(path)) as doc:
            return "\f".join(pg.get_text() for pg in doc)
    except ImportError:
        pass
    try:
        import pdfplumber  # type: ignore
        with pdfplumber.open(str(path)) as pdf:
            return "\f".join((pg.extract_text() or "") for pg in pdf.pages)
    except ImportError:
        return None


def _pdf_lines(text: str, path: Path, warnings: list[str]):
    """Split PDF text into lines; the first non-empty line of a page (the slide title) gets
    a "# " prefix so that heading rules apply to slide titles."""
    if not text.replace("\f", "").strip():
        warnings.append(f"{path}: no text layer (scanned image?); scan the source .pptx instead")
        return None
    lines: list[str] = []
    for page in text.split("\f"):
        titled = False
        for ln in page.splitlines():
            if not titled and ln.strip():
                ln, titled = "# " + ln, True
            lines.append(ln)
    return lines


def extract(path: Path, warnings: list[str]):
    suf = path.suffix.lower()
    try:
        if suf in (".md", ".json"):  # .json: only fill_inputs.json of an unfrozen run (see collect_files)
            return path.read_text(encoding="utf-8", errors="replace").splitlines()
        if suf == ".py":  # only the files selected by `code_scan` (docstrings and comments)
            return path.read_text(encoding="utf-8", errors="replace").splitlines()
        if suf == ".docx":
            return extract_docx(path)
        if suf == ".pptx":
            return extract_pptx(path, warnings)
        if suf == ".pdf":
            text = _pdf_text(path)
            if text is None:
                warnings.append(f"{path}: skipped (no PDF library; install pypdf)")
                return None
            return _pdf_lines(text, path, warnings)
    except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError) as exc:
        warnings.append(f"{path}: cannot read ({type(exc).__name__})")
    return None


# --------------------------------------------------------------------------- checking

def _norm_number(s: str) -> float:
    s = s.strip().replace("−", "-").replace("–", "-").replace(" ", "").replace(",", ".")
    return float(s.lstrip("+"))


def _rule_selected(rule: dict, selectors) -> bool:
    for s in selectors:
        if s == "*" or s == rule["id"] or (s.startswith("category:") and s[9:] == rule["category"]):
            return True
    return False


def _inline_ignores(lines, i):
    """Selectors from a `consistency-ignore:` marker on line i or i-1."""
    sels = []
    for j in (i, i - 1):
        if 0 <= j < len(lines):
            m = INLINE_RE.search(lines[j])
            if m:
                sels += [x.strip() for x in m.group(1).split(",") if x.strip()]
    return sels


def check_lines(lines, rel: str, group: str, rules, exemptions) -> list[Finding]:
    found: list[Finding] = []
    ex_sel = [s for e in exemptions if _match(rel, [e["path"]]) for s in e["rules"]]
    for i, line in enumerate(lines):
        if INLINE_ANY_RE.search(line) and not INLINE_RE.search(line):
            found.append(Finding(rel, i + 1, "ignore-without-reason", "config",
                                 line.strip()[:160], "consistency-ignore needs '-- <reason>'."))
        inline = _inline_ignores(lines, i)
        for r in rules:
            applies = r.get("applies_to", ["*"])
            if "*" not in applies and group not in applies:
                continue
            if group in r.get("skip_groups", []):
                continue
            if _rule_selected(r, ex_sel) or _rule_selected(r, inline):
                continue
            if r["_ctx"] is not None and not r["_ctx"].search(line):
                continue
            hit = None
            if r.get("type", "pattern") == "pattern":
                m = r["_re"].search(line)
                hit = m.group(0) if m else None
            else:
                for m in r["_re"].finditer(line):
                    val = _norm_number(m.group(1) if m.groups() else m.group(0))
                    cmp = abs(val) if r.get("abs") else val
                    if not any(abs(cmp - a) < 1e-9 for a in r["_allowed"]):
                        hit = m.group(0)
                        break
            if hit is None:
                continue
            w = int(r.get("window", 0))
            near = "\n".join(lines[max(0, i - w): i + w + 1])
            if r["_requires"] is not None and not r["_requires"].search(near):
                continue
            if r["_unless"] is not None and r["_unless"].search(near):
                continue
            snippet = line.strip()
            if len(snippet) > 160:
                k = max(snippet.find(hit), 0)
                snippet = snippet[max(0, k - 60): k + 100]
            found.append(Finding(rel, i + 1, r["id"], r["category"], snippet, r["explain"]))
    return found


def _exemption_active(e: dict, root: Path) -> bool:
    """An exemption may carry ``requires_file_text: {file, contains}``: it only applies when that
    file (relative to ``root``) exists and holds the text (e.g. the ERRATA entry that justifies it)."""
    req = e.get("requires_file_text")
    if not req:
        return True
    try:
        return req["contains"] in (Path(root) / req["file"]).read_text(encoding="utf-8")
    except (OSError, KeyError, UnicodeDecodeError):
        return False


def run_check(paths, root: Path = DEFAULT_ROOT, rules_path: Path = DEFAULT_RULES,
              use_default_ignore: bool = True):
    cfg = load_rules(rules_path)
    rules = [_compile(r) for r in cfg["rules"]]
    exemptions = [e for e in cfg.get("exemptions", []) if _exemption_active(e, root)]
    warnings: list[str] = []
    findings: list[Finding] = []
    files = collect_files(paths, root, cfg, use_default_ignore)
    for f in files:
        lines = extract(f, warnings)
        if lines is None:
            continue
        rel = _posix_rel(f, root)
        findings += check_lines(lines, rel, group_of(rel, cfg), rules, exemptions)
    return {"files": len(files), "findings": findings, "warnings": warnings}


def find_tokens(paths, root: Path = DEFAULT_ROOT, rules_path: Path = DEFAULT_RULES,
                use_default_ignore: bool = True):
    """Unfilled placeholders (`{{key}}`, `{chờ ...}`) as (path, line, text) tuples. They are not
    deviations (the files are legitimately waiting for data); use this before submitting."""
    cfg = load_rules(rules_path)
    warnings: list[str] = []
    out = []
    for f in collect_files(paths, root, cfg, use_default_ignore):
        lines = extract(f, warnings)
        if lines is None:
            continue
        rel = _posix_rel(f, root)
        for i, line in enumerate(lines, 1):
            out += [(rel, i, m.group(0)) for m in TOKEN_RE.finditer(line)]
    return out


def default_paths(root: Path):
    cands = (root / "docs", root / "report", root / "experiment", root / ".claude" / "skills", root / "README.md")
    return [p for p in cands if p.exists()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Document consistency checker (see module docstring).")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--rules", default=str(DEFAULT_RULES))
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="base for relative paths/groups")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--list-rules", action="store_true")
    ap.add_argument("--no-default-ignore", action="store_true",
                    help="also scan frozen evidence (runs/, Paper PDFs, BaoCaoDot*)")
    ap.add_argument("--tokens", action="store_true",
                    help="list unfilled {{key}} / {chờ ...} placeholders instead of checking rules "
                         "(exit 1 if any remain)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # Windows consoles default to cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        cfg = load_rules(Path(args.rules))
    except (ConfigError, OSError, json.JSONDecodeError) as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    if args.list_rules:
        for r in cfg["rules"]:
            print(f"{r['id']:28s} [{r['category']}] {r['explain']}")
        return 0
    root = Path(args.root)
    paths = args.paths or default_paths(root)
    if args.tokens:
        toks = find_tokens(paths, root, Path(args.rules), not args.no_default_ignore)
        for rel, line, text in toks:
            print(f"{rel}:{line}:token: {text}")
        print(f"\n{len(toks)} unfilled placeholder(s)", file=sys.stderr)
        return 1 if toks else 0
    res = run_check(paths, root, Path(args.rules), not args.no_default_ignore)
    if args.json:
        print(json.dumps({"files": res["files"], "warnings": res["warnings"],
                          "findings": [f.as_dict() for f in res["findings"]]},
                         ensure_ascii=False, indent=2))
    else:
        for f in res["findings"]:
            print(f"{f.path}:{f.line}:{f.rule}: {f.text}")
        for w in res["warnings"]:
            print(f"warning: {w}", file=sys.stderr)
        by: dict[str, int] = {}
        for f in res["findings"]:
            by[f.rule] = by.get(f.rule, 0) + 1
        print(f"\n{res['files']} file(s) scanned, {len(res['findings'])} deviation(s)"
              + (": " + ", ".join(f"{k}={v}" for k, v in sorted(by.items())) if by else ""),
              file=sys.stderr)
    return 1 if res["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
