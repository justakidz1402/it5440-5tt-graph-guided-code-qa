"""One isolated Claude Code CLI call per prompt.

    claude -p --tools "" --no-session-persistence --strict-mcp-config
           --disable-slash-commands --setting-sources "" --system-prompt SYSTEM_PROMPT
           [--bare]  --output-format json --model MODEL      (prompt on stdin, cwd = empty temp dir)

What this isolates, and what it does not:

* Every call is a fresh process: no built-in tools (so no Read/Grep on the repo),
  no MCP servers, no saved session, no slash commands/skills, no user/project/local
  settings (so no settings-defined hooks), a fixed system prompt, and a working
  directory that is a new empty temp folder (so no project CLAUDE.md or memory is
  found from the cwd). Nothing from an earlier prompt can reach a later one.
* This is a best-effort reduction, not a proof. Claude Code may still load things
  these flags do not name (for example managed/organisation policy or plugin hooks,
  and user-level memory when `--bare` is not used). `--bare` removes hooks, auto-memory
  and CLAUDE.md discovery, but needs ANTHROPIC_API_KEY (OAuth is never read), so it is
  only added when that variable is set (or when bare=True is asked for explicitly).
  `claude_bridge.py probe MODEL` shows what a call can still see; run it before a
  real batch and keep the output with the run.
* Temperature and seed cannot be set through the CLI; the run records that.
* Every flag is checked against `claude --help` before the first call. A flag the
  installed CLI does not list raises ClaudeConfigError; it is never dropped silently.

The model must be named explicitly and is recorded with every row; the model id
the CLI reports back (modelUsage in the JSON result) is returned too, so a run
can show which model actually answered. This file is used by claude_bridge.py and
ask.py; it does not import ask.py (which pulls in the retrievers).
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

TIMEOUT_S = 600
SYSTEM_PROMPT = ("You answer or grade strictly from the text given in the user message. "
                 "You have no other source of information.")
# flags every isolated call relies on; each must appear in `claude --help`
ISOLATION_FLAGS = ("--tools", "--no-session-persistence", "--strict-mcp-config",
                   "--disable-slash-commands", "--setting-sources", "--system-prompt")
BASE_FLAGS = ("--output-format", "--model")
NOT_CONTROLLED = "temperature and seed are not controllable through the claude CLI"


class ClaudeConfigError(RuntimeError):
    """The CLI is missing or does not support a required flag: retrying cannot help."""


class ClaudeCallError(RuntimeError):
    """A call failed. The message never contains text the model or the CLI printed
    (that text may be company code or private memory); it carries lengths, a short
    hash and a few fixed hints instead, so it is safe to print and to store."""


_HINTS = ("rate limit", "overloaded", "429", "529", "timeout", "timed out", "login", "authentication",
          "api key", "credit", "quota", "network", "connection")


def redact(text: object) -> str:
    """`len=N sha256=XXXXXXXX` for a text that must not be printed."""
    t = text if isinstance(text, str) else str(text)
    return f"len={len(t)} sha256={hashlib.sha256(t.encode('utf-8', 'replace')).hexdigest()[:8]}"


def _hints(text: str) -> str:
    low = text.lower()
    found = [h for h in _HINTS if h in low]
    return f" hints={found}" if found else ""


@dataclass(frozen=True)
class ClaudeReply:
    text: str
    model_reported: list[str] | None   # model ids from the CLI's modelUsage, if given


# stderr wording of a CLI that rejects a flag/argument: a config problem, so retrying cannot help
_BAD_FLAG = re.compile(r"unknown (option|argument|flag)|unrecognized (option|argument|arguments|flag)"
                       r"|invalid (option|flag)|(option|flag) .{0,40}(is not|isn't) (recognized|supported)"
                       r"|did you mean --", re.I)


def bare_wanted(bare: bool | None = None) -> bool:
    """None = automatic: use --bare only when ANTHROPIC_API_KEY is set."""
    return bool(os.environ.get("ANTHROPIC_API_KEY")) if bare is None else bool(bare)


def command(model: str, exe: str = "claude", *, isolate: bool = True,
            bare: bool | None = None) -> list[str]:
    if not model or not model.strip():
        raise ValueError("a Claude model name is required (the id your CLI accepts, e.g. from "
                         "`claude --help`); it is recorded per row")
    cmd = [exe, "-p", "--tools", "", "--no-session-persistence", "--strict-mcp-config"]
    if isolate:
        cmd += ["--disable-slash-commands", "--setting-sources", "", "--system-prompt", SYSTEM_PROMPT]
        if bare_wanted(bare):
            cmd.append("--bare")
    return cmd + ["--output-format", "json", "--model", model.strip()]


def flags_in(cmd: list[str]) -> list[str]:
    return [a for a in cmd if a.startswith("--")]


@functools.lru_cache(maxsize=4)
def help_text(exe: str) -> str:
    r = subprocess.run([exe, "--help"], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=60)
    return r.stdout + r.stderr


def check_flags(cmd: list[str], exe: str) -> None:
    """Raise ClaudeConfigError if the installed CLI does not list a flag used in cmd."""
    h = help_text(exe)
    missing = [f for f in flags_in(cmd) if not re.search(rf"(?<![\w-]){re.escape(f)}(?![\w-])", h)]
    if missing:
        raise ClaudeConfigError(f"the installed claude CLI does not list {missing} in --help; "
                                "update the CLI or change claude_cli.command() deliberately "
                                "(isolation flags are never skipped silently)")


def cli_version(exe: str | None = None) -> str:
    exe = exe or shutil.which("claude")
    if not exe:
        return "unknown (claude not found on PATH)"
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, encoding="utf-8",
                           timeout=60)
        return (r.stdout or r.stderr).strip() or "unknown"
    except (OSError, subprocess.SubprocessError) as e:
        return f"unknown ({type(e).__name__})"


def bare_setting(bare: bool | None) -> str:
    return "auto (ANTHROPIC_API_KEY)" if bare is None else ("on" if bare else "off")


def describe(model: str, *, isolate: bool = True, bare: bool | None = None) -> dict:
    """What one call looks like, for claude_run_meta.json (no process is started)."""
    cmd = command(model, isolate=isolate, bare=bare)
    return {"flags": flags_in(cmd), "isolate": isolate, "bare": "--bare" in cmd,
            "bare_setting": bare_setting(bare),
            "system_prompt": SYSTEM_PROMPT if isolate else "(CLI default)",
            "cwd": "new empty temp folder per call" if isolate else "caller's cwd",
            "not_controlled": NOT_CONTROLLED}


def run_raw(prompt: str, model: str, *, isolate: bool = True, bare: bool | None = None,
            argv_out: list | None = None) -> str:
    """Send one prompt, return the CLI's stdout (the JSON result) unparsed.
    argv_out, if given, receives a copy of the exact argument list that was run
    (the prompt goes through stdin, so it is not in it)."""
    exe = shutil.which("claude")
    if exe is None:
        raise ClaudeConfigError("Claude Code CLI ('claude') not found on PATH")
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        print(f"[warning] {exe} is a .cmd/.bat wrapper: cmd.exe re-parses the arguments, so empty "
              "arguments (--tools \"\", --setting-sources \"\") are only trusted if the wrapper passes "
              "%* through; prefer claude.exe, and read argv in probe_report.json", file=sys.stderr, flush=True)
    cmd = command(model, exe, isolate=isolate, bare=bare)
    if isolate and "--bare" in cmd and not os.environ.get("ANTHROPIC_API_KEY"):
        raise ClaudeConfigError("--bare was asked for but ANTHROPIC_API_KEY is not set (--bare never reads "
                                "OAuth/keychain); set the variable or pass --no-bare")
    check_flags(cmd, exe)
    if argv_out is not None:
        argv_out[:] = list(cmd)
    kw = dict(input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT_S)
    if isolate:
        with tempfile.TemporaryDirectory(prefix="claude_iso_") as empty:
            r = subprocess.run(cmd, cwd=empty, **kw)
    else:
        r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        err = r.stderr or ""
        if _BAD_FLAG.search(err):                   # the CLI refused a flag: same failure every retry
            raise ClaudeConfigError(f"claude -p rejected an argument (exit {r.returncode}); stderr "
                                    f"{redact(err)}; check `claude --help` against claude_cli.command()")
        raise ClaudeCallError(f"claude -p failed (exit {r.returncode}); stderr {redact(err)}{_hints(err)}")
    return r.stdout


def call(prompt: str, model: str, *, isolate: bool = True, bare: bool | None = None) -> ClaudeReply:
    return parse(run_raw(prompt, model, isolate=isolate, bare=bare))


def parse(stdout: str) -> ClaudeReply:
    """Read the --output-format json result: one object, or a list of events whose
    last item is the {"type": "result"} object."""
    try:
        body = json.loads(stdout)
    except json.JSONDecodeError as e:
        raise ClaudeCallError(f"claude -p did not return JSON (stdout {redact(stdout)})") from e
    if isinstance(body, list):
        results = [b for b in body if isinstance(b, dict) and b.get("type") == "result"]
        if not results:
            raise ClaudeCallError("claude -p returned a JSON list with no result object")
        body = results[-1]
    if not isinstance(body, dict):
        raise ClaudeCallError("claude -p returned JSON that is not an object")
    if body.get("is_error"):
        res = str(body.get("result"))
        raise ClaudeCallError(f"claude -p reported an error (subtype {str(body.get('subtype'))[:40]!r}; "
                              f"result {redact(res)}){_hints(res)}")
    text = body.get("result")
    if not isinstance(text, str) or not text.strip():
        raise ClaudeCallError("claude -p returned an empty result")
    usage = body.get("modelUsage")
    reported = sorted(usage) if isinstance(usage, dict) and usage else None
    return ClaudeReply(text=text.strip(), model_reported=reported)
