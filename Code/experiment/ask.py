"""Interactive code Q&A for developers (the tool used in the RQ3 user study).

    python ask.py "How are provider requests throttled?"
    python ask.py --config B1 "..."      # any configuration, default B3
    python ask.py                        # interactive prompt

Runs fully locally (Ollama); shows the evidence (file + lines) before the answer
so the developer can verify it.
"""
from __future__ import annotations

import sys
import time

import config as C
import retrievers as R
import units as U
from run import ANSWER_PROMPT, generate


def ask(question: str, config: str = "B3") -> None:
    t0 = time.perf_counter()
    packed = U.pack(R.CONFIGS[config](question))
    print(f"\n[{config}] evidence ({sum(U.estimate_tokens(u.render()) for u in packed)} tokens):")
    for u in packed:
        print(f"  - {u.file}:{u.start}-{u.end}  {u.key.split('::')[-1] if u.key else ''}")
    answer, _ = generate(ANSWER_PROMPT.format(context=U.render_context(packed), question=question))
    print(f"\n{answer}\n\n({time.perf_counter() - t0:.1f}s, model {C.CHAT_MODEL})")


if __name__ == "__main__":
    args = sys.argv[1:]
    cfg = "B3"
    if args[:1] == ["--config"]:
        cfg, args = args[1], args[2:]
    if args:
        ask(" ".join(args), cfg)
    else:
        try:
            while q := input("\nQuestion (empty to quit): ").strip():
                ask(q, cfg)
        except (EOFError, KeyboardInterrupt):
            pass
