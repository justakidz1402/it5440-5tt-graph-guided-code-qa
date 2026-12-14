"""Interactive code Q&A for developers (the tool used in the RQ3 user study).

    python ask.py "How are provider requests throttled?"
    python ask.py --config B1 "..."      # any configuration, default B3
    python ask.py --claude "..."         # answer with Claude Code CLI instead of Ollama
    python ask.py                        # interactive prompt

By default runs fully locally (Ollama); shows the evidence (file + lines) before
the answer so the developer can verify it.

--claude keeps the same retrieval and prompt but sends the prompt (including the
retrieved company code) to Claude via `claude -p` with every tool disabled, so
Claude answers from the retrieved context only. Model: EXP_CLAUDE_MODEL (default:
the CLI's own default).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time

import config as C
import retrievers as R
import units as U
from run import ANSWER_PROMPT, generate

CLAUDE_MODEL = os.getenv("EXP_CLAUDE_MODEL")


def generate_claude(prompt: str) -> str:
    exe = shutil.which("claude")
    if exe is None:
        raise RuntimeError("Claude Code CLI ('claude') not found on PATH")
    cmd = [exe, "-p", "--tools", "", "--no-session-persistence", "--strict-mcp-config"]
    if CLAUDE_MODEL:
        cmd += ["--model", CLAUDE_MODEL]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"claude -p failed ({r.returncode}): {r.stderr.strip()[:500]}")
    return r.stdout.strip()


def ask(question: str, config: str = "B3", use_claude: bool = False) -> None:
    t0 = time.perf_counter()
    packed = U.pack(R.CONFIGS[config](question))
    print(f"\n[{config}] evidence ({sum(U.estimate_tokens(u.render()) for u in packed)} tokens):")
    for u in packed:
        print(f"  - {u.file}:{u.start}-{u.end}  {u.key.split('::')[-1] if u.key else ''}")
    prompt = ANSWER_PROMPT.format(context=U.render_context(packed), question=question)
    if use_claude:
        answer, model = generate_claude(prompt), f"claude ({CLAUDE_MODEL or 'CLI default'})"
    else:
        (answer, _), model = generate(prompt), C.CHAT_MODEL
    print(f"\n{answer}\n\n({time.perf_counter() - t0:.1f}s, model {model})")


if __name__ == "__main__":
    args = sys.argv[1:]
    cfg, use_claude = "B3", False
    while args[:1] in (["--config"], ["--claude"]):
        if args[0] == "--claude":
            use_claude, args = True, args[1:]
        else:
            cfg, args = args[1], args[2:]
    if cfg not in R.CONFIGS:
        sys.exit(f"unknown config {cfg!r}; choose one of {', '.join(R.CONFIGS)}")
    if args:
        ask(" ".join(args), cfg, use_claude)
    else:
        try:
            while q := input("\nQuestion (empty to quit): ").strip():
                ask(q, cfg, use_claude)
        except (EOFError, KeyboardInterrupt):
            pass
