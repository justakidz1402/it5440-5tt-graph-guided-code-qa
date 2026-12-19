"""Safety scan for a folder that is about to become the public copy of the repository.

It looks for things that must not be published and prints ``path:line:type`` only; it
never prints the matched text (a secret that is reported must not be copied into a log).
It writes nothing: no report file, no cache. Exit code 0 = nothing found, 1 = findings,
2 = usage error.

Finding types
-------------
forbidden-path   a path that must not ship (HAFT-Trucking/, experiment/corpus/, the root
                 docs/, .claude/, docs/superpowers/, HAFT_BaoCao_*)
forbidden-name   the text mentions one of those names (e.g. a HAFT_BaoCao_* folder)
email            an e-mail address (documentation placeholders are ignored)
phone            a Vietnamese-style phone number
personal-path    an absolute path on a personal machine (D:\\HUST..., C:\\Users\\..., also
                 JSON-escaped, /home/<x>/, /Users/<x>/), including inside JSON files
secret           an API key / token / private key header / ``key = "..."`` assignment
person-name      a person's name where only a code (U<n>, C<n>) is allowed (JSON keys such
                 as name/ten/user, or a filled "Họ tên:" line in a survey/pilot/log file)
needs-decision   a file the team has to decide about before publishing (sufficiency_key.json,
                 the old copies under examples/oss-demo/corpus/)
fixture-review   a .json/.jsonl file under tests/fixtures/ that still holds model-produced text
                 (a content-bearing or long string value that is not a "<REDACTED len=N>"
                 placeholder); sanitise it before publishing
docx-author      a docx/pptx/xlsx whose docProps/core.xml names a creator or lastModifiedBy
                 (reported at line 0; the value is never printed)
docx-date-anomaly a docx/pptx/xlsx whose docProps/core.xml created/modified date is before 2026
                 (a template default such as 2013) or lies in the future (line 0)

PDF files are NOT scanned (no text extraction here): check them by hand (author metadata,
signatures, e-mail addresses). The run prints how many PDFs were left unchecked.

Known tracked leaks it must keep reporting: experiment/results/manifest.json (``ROOT`` is an
absolute path on the author's machine) and experiment/graphify-out/.graphify_root (same).
Sample strings in this file and in tests/test_public_scan.py, and drive paths whose first
folder is plainly an example (ci, pilot, tmp, ...), are not reported; ``--scan-self`` re-enables
the first.

User codes ``U<n>`` (pilot users) and ``C<n>`` (survey cases) are allowed.

Usage:
    python public_scan.py ../it5440-5tt-submit
    python public_scan.py DIR [--exclude GLOB ...] [--max-bytes N] [--json]
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

# Never descended into: version-control metadata and caches (not part of what ships).
# ``.playwright-mcp`` is the browser tool's scratch folder (console logs, snapshots), never part of
# the project; it is kept out of git by .gitignore, so it is skipped here to keep a local scan quiet.
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".playwright-mcp"}

# Consecutive path components that make a path forbidden. ``anchored`` = only at the root.
FORBIDDEN_SEQUENCES = [
    (("haft-trucking",), False),
    (("experiment", "corpus"), False),
    (("docs",), True),
    ((".claude",), False),
    (("docs", "superpowers"), False),
]
FORBIDDEN_NAME_GLOBS = ["haft_baocao_*"]
# What a leak of those names looks like inside a document.
FORBIDDEN_TEXT_RE = re.compile(r"HAFT_BaoCao_\w*")

# Files to decide about, matched on the trailing components of the relative path.
DECISION_SUFFIXES = [
    ("sufficiency_key.json",),
    ("examples", "oss-demo", "corpus", "claude_bridge.py"),
    ("examples", "oss-demo", "corpus", "linkcheck.py"),
]

# The trailing lookahead stops a decorator such as ``@app.exception_handler`` (preceded by the
# ``n`` of a JSON-escaped newline) from being read as an address: a real address does
# not continue with a word character or underscore after its top-level domain.
EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w-])")
EMAIL_OK_DOMAINS = {"example.com", "example.org", "example.net", "anthropic.com", "users.noreply.github.com"}
EMAIL_OK_LOCAL = {"noreply", "no-reply"}
# Separators are space/hyphen only: "." would turn decimals such as 0.57517625 into phones.
PHONE_RE = re.compile(r"(?<![\w.,/\\-])(?!0123456789)(?:\+84|0)[ -]?\d{2,3}[ -]?\d{3}[ -]?\d{3,4}(?![\w.-])")
# First folder of a drive path that is obviously an example, not somebody's machine
# (``C:\ci\runs\repo``, ``D:/pilot/u3.jsonl`` in usage text). Everything else is reported.
EXAMPLE_PATH_ROOTS = {"ci", "pilot", "tmp", "temp", "example", "examples", "path", "foo", "bar", "repo", "logs"}
DRIVE_ROOT_RE = re.compile(r"^[A-Za-z]:(?:\\{1,4}|/)([^\\/]+)")
# The scanner and its own test hold sample strings (patterns, fake paths, folder names).
SELF_SAMPLE_FILES = {"public_scan.py", "test_public_scan.py"}
SELF_SAMPLE_KINDS = {"forbidden-name", "personal-path", "phone"}
PERSONAL_PATH_RES = [
    # drive path; the lookahead drops a source-code escape such as the `a:\n` in `"if x in a:\n"`
    re.compile(r"(?<![A-Za-z])[A-Za-z]:(?:\\{1,4}|/)(?![ntrbfv0](?!\w))[^\s\"'<>|*?]+"),  # D:\HUST..., C:\\Users\\...
    re.compile(r"(?<![\w.])/(?:c|d|e)/Users/[^\s\"'/]+", re.IGNORECASE),    # Git-Bash form
    re.compile(r"(?<![\w.])/(?:home|Users)/[A-Za-z0-9._-]+/"),
]
SECRET_RES = [
    re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"),
    re.compile(r"(?<![\w-])sk-[A-Za-z0-9]{20,}"),
    re.compile(r"\b(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d)[\"']?\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{24,}"),
]
SECRET_FILE_NAMES = {".env", "id_rsa", "id_ed25519", "credentials.json"}
SECRET_FILE_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}

NAME_KEYS = {"name", "ten", "ho_ten", "hoten", "full_name", "fullname", "user_name", "username",
             "nguoi_dung", "respondent", "nguoi_tra_loi"}
CODE_RE = re.compile(r"^(?:U\d{1,3}|U\?|C\d{1,2}|)$")
PERSON_FILE_HINTS = ("khao-sat", "survey", "pilot", "log", "bien-ban")
NAME_LINE_RE = re.compile(r"(?i)^\W*(?:họ\s*(?:và\s*)?tên|tên người|full name|name)\s*[:：]\s*(.*)$")
PLACEHOLDER_RE = re.compile(r"^[\s…._\-–\[\]()\\/?☐]*$")

TEXT_ARCHIVES = {".docx", ".pptx", ".xlsx"}
# Authoring tools that put a generic (non-personal) creator in docProps/core.xml.
# (Word writes "Un-named" when no author is set; the team's agreed metadata author is "Nhóm 5TT - IT5440".)
GENERIC_AUTHORS = {"python-docx", "python-pptx", "openpyxl", "unknown", "un-named", "unnamed", "nhóm 5tt - it5440"}
DATE_RE = re.compile(r"<dcterms:(?:created|modified)[^>]*>(\d{4})-(\d{2})-(\d{2})")
MIN_DOC_YEAR = 2026
AUTHOR_RE = re.compile(r"<(?:dc:creator|cp:lastModifiedBy)>([^<]*)</(?:dc:creator|cp:lastModifiedBy)>")

# Fixtures: JSON string values that carry model-produced text.
FIXTURE_DIR = ("tests", "fixtures")
REDACTED_RE = re.compile(r"^<REDACTED len=\d+>$")
JSON_STR_PAIR_RE = re.compile(r'"([^"\\]+)"\s*:\s*"((?:[^"\\]|\\.)*)"')
FIXTURE_CONTENT_KEYS = {"result", "text", "content", "memory", "gitstatus", "cwd", "message",
                        "prompt", "system_prompt", "stderr", "stdout", "error"}
FIXTURE_LONG_VALUE = 80


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str

    def render(self) -> str:
        return f"{self.path}:{self.line}:{self.kind}"


def _components(rel: str) -> list[str]:
    return [p.casefold() for p in rel.replace("\\", "/").split("/") if p]


def _has_sequence(parts: list[str], seq: tuple[str, ...], anchored: bool) -> bool:
    n = len(seq)
    starts = [0] if anchored else range(0, len(parts) - n + 1)
    return any(tuple(parts[i:i + n]) == seq for i in starts)


def forbidden_path(rel: str) -> bool:
    parts = _components(rel)
    if any(fnmatch.fnmatchcase(p, g) for p in parts for g in FORBIDDEN_NAME_GLOBS):
        return True
    return any(_has_sequence(parts, seq, anchored) for seq, anchored in FORBIDDEN_SEQUENCES)


def fixture_file(rel: str) -> bool:
    parts = _components(rel)
    return any(tuple(parts[i:i + 2]) == FIXTURE_DIR for i in range(len(parts) - 1))


def _fixture_line_unsanitised(line: str) -> bool:
    for m in JSON_STR_PAIR_RE.finditer(line):
        key, val = m.group(1).casefold(), m.group(2)
        if REDACTED_RE.match(val):
            continue
        if (key in FIXTURE_CONTENT_KEYS and val) or len(val) >= FIXTURE_LONG_VALUE:
            return True
    return False


def decision_file(rel: str) -> bool:
    parts = _components(rel)
    return any(len(parts) >= len(s) and tuple(parts[-len(s):]) == s for s in DECISION_SUFFIXES)


def _email_ok(match: str) -> bool:
    local, _, domain = match.rpartition("@")
    return domain.casefold() in EMAIL_OK_DOMAINS or local.casefold() in EMAIL_OK_LOCAL


def _personal_path_hit(line: str) -> bool:
    for i, rx in enumerate(PERSONAL_PATH_RES):
        for m in rx.finditer(line):
            first = DRIVE_ROOT_RE.match(m.group(0)) if i == 0 else None
            if first and first.group(1).casefold() in EXAMPLE_PATH_ROOTS:
                continue
            return True
    return False


def scan_text(text: str, rel: str, scan_self: bool = False) -> list[Finding]:
    """Content findings for one file's text. Never returns matched values.

    ``public_scan.py`` and ``test_public_scan.py`` hold sample strings on purpose; their
    forbidden-name / personal-path / phone findings are dropped unless ``scan_self`` is set
    (e-mail, secret and the other kinds are still reported there)."""
    out: list[Finding] = []
    base = os.path.basename(rel).casefold()
    sample_file = (not scan_self) and base in SELF_SAMPLE_FILES
    person_file = any(h in rel.casefold() for h in PERSON_FILE_HINTS)
    is_json = base.endswith((".json", ".jsonl"))
    fixture = fixture_file(rel) and is_json
    for no, line in enumerate(text.splitlines(), 1):
        kinds: list[str] = []
        if FORBIDDEN_TEXT_RE.search(line):
            kinds.append("forbidden-name")
        if any(not _email_ok(m.group(0)) for m in EMAIL_RE.finditer(line)):
            kinds.append("email")
        if PHONE_RE.search(line):
            kinds.append("phone")
        if _personal_path_hit(line):
            kinds.append("personal-path")
        if any(r.search(line) for r in SECRET_RES):
            kinds.append("secret")
        if is_json:
            if _json_name_value(line):
                kinds.append("person-name")
        elif person_file:
            m = NAME_LINE_RE.match(line)
            if m and not PLACEHOLDER_RE.match(m.group(1)):
                kinds.append("person-name")
        if fixture and _fixture_line_unsanitised(line):
            kinds.append("fixture-review")
        if sample_file:
            kinds = [k for k in kinds if k not in SELF_SAMPLE_KINDS]
        out.extend(Finding(rel, no, k) for k in kinds)
    return out


def docx_author_finding(path: Path, rel: str) -> Finding | None:
    """A ``docx-author`` finding when core.xml names a non-generic creator/lastModifiedBy."""
    try:
        with zipfile.ZipFile(path) as z:
            if "docProps/core.xml" not in z.namelist():
                return None
            xml = z.read("docProps/core.xml").decode("utf-8", errors="replace")
    except (zipfile.BadZipFile, OSError):
        return None
    for m in AUTHOR_RE.finditer(xml):
        v = m.group(1).strip()
        if v and v.casefold() not in GENERIC_AUTHORS:
            return Finding(rel, 0, "docx-author")
    return None


def docx_date_finding(path: Path, rel: str, today: date | None = None) -> Finding | None:
    """A ``docx-date-anomaly`` finding when core.xml created/modified is before 2026 or in the future."""
    today = today or date.today()
    try:
        with zipfile.ZipFile(path) as z:
            if "docProps/core.xml" not in z.namelist():
                return None
            xml = z.read("docProps/core.xml").decode("utf-8", errors="replace")
    except (zipfile.BadZipFile, OSError):
        return None
    for m in DATE_RE.finditer(xml):
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return Finding(rel, 0, "docx-date-anomaly")
        if d.year < MIN_DOC_YEAR or d > today:
            return Finding(rel, 0, "docx-date-anomaly")
    return None


def _json_name_value(line: str) -> bool:
    """True if a JSON(L) line has a name-like key with a value that is not a plain code."""
    s = line.strip()
    if not s or s[0] not in "{[\"":
        return False
    try:
        obj = json.loads(s.rstrip(","))
    except ValueError:
        m = re.match(r'^\s*"([^"]+)"\s*:\s*"([^"]*)"\s*,?\s*$', line)
        return bool(m and m.group(1).casefold() in NAME_KEYS and _is_person_value(m.group(2)))
    return _walk_names(obj)


def _is_person_value(v: str) -> bool:
    """A name-key value that can be a person: not a code and capitalised. Config values such as
    ``{"name": "history"}`` (rule or group names) start in lower case and are not reported."""
    return not CODE_RE.match(v) and v[:1].isupper()


def _walk_names(obj) -> bool:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and isinstance(v, str) and not CODE_RE.match(v) \
                    and (k == "user" or (k.casefold() in NAME_KEYS and _is_person_value(v))):
                return True
            if _walk_names(v):
                return True
    elif isinstance(obj, list):
        return any(_walk_names(v) for v in obj)
    return False


def _read_text(path: Path, max_bytes: int) -> str | None:
    """Decoded text, or None when the file is binary / too large / unreadable."""
    try:
        if path.suffix.casefold() in TEXT_ARCHIVES:
            return _archive_text(path, max_bytes)
        if path.stat().st_size > max_bytes:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def _archive_text(path: Path, max_bytes: int) -> str | None:
    try:
        with zipfile.ZipFile(path) as z:
            parts = []
            for name in z.namelist():
                if name.endswith(".xml") and z.getinfo(name).file_size <= max_bytes:
                    xml = z.read(name).decode("utf-8", errors="replace")
                    xml = re.sub(r"</(?:w:p|a:p|row)>", "\n", xml)
                    parts.append(re.sub(r"<[^>]+>", "", xml))
            return "\n".join(parts)
    except (zipfile.BadZipFile, OSError):
        return None


def scan_tree(root: Path, excludes: list[str] | None = None,
              max_bytes: int = 5_000_000, scan_self: bool = False) -> tuple[list[Finding], dict]:
    """Walk ``root`` and return (findings, stats). Writes nothing."""
    root = Path(root)
    excludes = excludes or []
    findings: list[Finding] = []
    stats = {"files": 0, "skipped_binary_or_large": 0, "pdf_unchecked": 0}

    def excluded(rel: str) -> bool:
        return any(fnmatch.fnmatch(rel, g) or fnmatch.fnmatch(os.path.basename(rel), g) for g in excludes)

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        reldir = os.path.relpath(dirpath, root).replace("\\", "/")
        inside_forbidden = reldir != "." and forbidden_path(reldir)
        for d in dirnames:  # a folder name alone is a leak, even when empty; report the top one only
            rd = d if reldir == "." else f"{reldir}/{d}"
            if not inside_forbidden and forbidden_path(rd) and not excluded(rd):
                findings.append(Finding(rd + "/", 0, "forbidden-path"))
        for name in sorted(filenames):
            rel = name if reldir == "." else f"{reldir}/{name}"
            if excluded(rel):
                continue
            stats["files"] += 1
            if decision_file(rel):
                findings.append(Finding(rel, 0, "needs-decision"))
            low = name.casefold()
            if low in SECRET_FILE_NAMES or Path(low).suffix in SECRET_FILE_SUFFIXES:
                findings.append(Finding(rel, 0, "secret"))
            suffix = Path(low).suffix
            if suffix == ".pdf":
                stats["pdf_unchecked"] += 1
            if suffix in TEXT_ARCHIVES:
                af = docx_author_finding(Path(dirpath) / name, rel)
                if af:
                    findings.append(af)
                df = docx_date_finding(Path(dirpath) / name, rel)
                if df:
                    findings.append(df)
            text = _read_text(Path(dirpath) / name, max_bytes)
            if text is None:
                stats["skipped_binary_or_large"] += 1
                continue
            findings.extend(scan_text(text, rel, scan_self))
    findings.sort(key=lambda f: (f.path, f.line, f.kind))
    return findings, stats


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Scan a folder for content that must not be published.",
        epilog="PDF files are not scanned: check their text and author metadata by hand.")
    ap.add_argument("root", help="folder to scan (e.g. ../it5440-5tt-submit)")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="skip paths matching GLOB (relative path or file name); repeatable")
    ap.add_argument("--max-bytes", type=int, default=5_000_000, help="skip the content scan of larger files")
    ap.add_argument("--scan-self", action="store_true",
                    help="also report forbidden-name/personal-path/phone sample strings inside "
                         "public_scan.py and test_public_scan.py (skipped by default)")
    ap.add_argument("--json", action="store_true", help="print findings as JSON (still no values)")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    findings, stats = scan_tree(root, args.exclude, args.max_bytes, args.scan_self)
    if args.json:
        print(json.dumps([f.__dict__ for f in findings], ensure_ascii=False, indent=1))
    else:
        for f in findings:
            print(f.render())
    kinds: dict[str, int] = {}
    for f in findings:
        kinds[f.kind] = kinds.get(f.kind, 0) + 1
    print(f"scanned {stats['files']} files ({stats['skipped_binary_or_large']} binary/large not read; "
          f"{stats['pdf_unchecked']} PDF to check by hand); "
          f"{len(findings)} findings {kinds or ''}".rstrip(), file=sys.stderr)
    return 1 if findings else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
