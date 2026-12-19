"""Interactive code Q&A for developers (the tool used in the RQ3 user study and the HAFC pilot).

    python ask.py "How are provider requests throttled?"
    python ask.py --config B3 "..."      # any configuration; default B1f (the pilot default)
    python ask.py --claude --model MODEL "..."   # answer with Claude Code CLI instead of Ollama
    python ask.py                        # interactive prompt (asks for a rating after each answer)
    python ask.py --user U3 --rate "..." # pilot: pseudonymous participant code + rating prompt

By default runs fully locally (Ollama); shows the evidence (file + lines) before
the answer so the developer can verify it.

--claude keeps the same retrieval and prompt but sends the prompt (including the
retrieved company code) to Claude via claude_cli.call (`claude -p`), one independent call per
question, with flags that reduce what the CLI loads (no tools, MCP, saved session or
settings sources). This is a best-effort reduction, not a verified guarantee: the CLI may
still load things those flags do not name, and the check (`claude_bridge.py probe`) was run on 2026-12-15
and reported isolated_cleanly=False. See claude_cli.py for what is and is not isolated.
Model: required, from --model or EXP_CLAUDE_MODEL; the model the CLI reports back
(`model_reported`) is what the pilot log records.

Pilot log (plan A.2): every question is appended to a JSONL log (default
pilot_logs/pilot.jsonl, or EXP_PILOT_LOG / --log PATH; --no-log turns it off). The log
holds the question, configuration, evidence locations (file, lines, symbol name),
timings, model and the optional rating. Evidence is stored as locations only (no code);
the question and note are stored as typed and CAN contain code if the user pasted it. See pilot.py and
docs/HUONG-DAN-HAFC.md.
"""
from __future__ import annotations

import argparse
import os
import sys

import pilot as P

CLAUDE_MODEL = os.getenv("EXP_CLAUDE_MODEL")
CONFIG_NAMES = ("B0", "B1", "B1f", "B2", "B3")


def require_claude_model() -> str:
    """The Claude model name is mandatory (no silent CLI default): --model or EXP_CLAUDE_MODEL."""
    if not (CLAUDE_MODEL and CLAUDE_MODEL.strip()):
        raise RuntimeError("--claude cần tên mô hình: đặt EXP_CLAUDE_MODEL hoặc --model "
                           "(tên do nhóm khai báo, ví dụ: tên model do CLI nhận)")
    return CLAUDE_MODEL.strip()


def generate_claude_reply(prompt: str):
    """One call through claude_cli.call (reduced context, see claude_cli.py); returns ClaudeReply (text, model_reported)."""
    import claude_cli
    return claude_cli.call(prompt, require_claude_model())


def generate_claude(prompt: str) -> str:
    return generate_claude_reply(prompt).text


def ask(question: str, config: str = P.DEFAULT_CONFIG, use_claude: bool = False, *,
        user: str = P.UNSET_USER, log_path=P.LOG_PATH, log_answer: bool = False) -> dict:
    res = P.answer_question(question, config, use_claude=use_claude, user=user,
                            log_path=log_path, log_answer=log_answer)
    print(f"\n[{config}] evidence ({res['context_tokens']} tokens):")
    for e in res["evidence"]:
        print(f"  - {e['file']}:{e['start']}-{e['end']}  {e['symbol']}")
    print(f"\n{res['answer']}\n\n({res['total_s']:.1f}s: retrieval {res['retrieval_s']:.1f}s, "
          f"answer {res['answer_s']:.1f}s; model {res['model']})")
    if log_path is not None:
        print(f"[log] turn {res['turn_id']} -> {log_path}")
    return res


def _pick(prompt: str, choices: dict[str, object]):
    """Read one optional choice; empty input = skip (None)."""
    while True:
        s = input(prompt).strip().lower()
        if not s:
            return None
        if s in choices:
            return choices[s]
        print(f"  chọn một trong: {', '.join(choices)} (Enter để bỏ qua)")


def rate_interactive(turn_id: str, *, user: str, log_path) -> dict | None:
    """Ask the user to rate the answer just shown; every field may be skipped with Enter."""
    if log_path is None:
        return None
    print("Đánh giá câu trả lời (Enter để bỏ qua từng mục):")
    correctness = _pick("  Đúng? d=đúng, m=đúng một phần, s=sai, h=gây hiểu lầm, c=chưa kiểm: ",
                        {"d": "dung", "m": "dung_mot_phan", "s": "sai", "h": "gay_hieu_lam",
                         "c": "chua_kiem"})
    useful = _pick("  Hữu ích 0/1/2: ", {"0": 0, "1": 1, "2": 2})
    saved = _pick("  Tiết kiệm thời gian? c=có, k=không, r=không rõ: ",
                  {"c": "co", "k": "khong", "r": "khong_ro"})
    minutes = None
    if saved == "co":
        s = input("  Ước lượng số phút tiết kiệm (Enter bỏ qua): ").strip().replace(",", ".")
        try:
            minutes = float(s) if s else None
        except ValueError:
            minutes = None
    note = input("  Ghi chú (không dán mã nguồn): ").strip()
    if all(v in (None, "") for v in (correctness, useful, saved, minutes, note)):
        return None
    try:
        return P.rate_turn(turn_id, user=user, log_path=log_path, useful=useful,
                           correctness=correctness, saved_time=saved, saved_minutes=minutes, note=note)
    except ValueError as e:
        print(f"  (không ghi đánh giá: {e})")
        return None


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Hỏi–đáp mã nguồn (B1f mặc định) + nhật ký pilot.")
    ap.add_argument("--config", default=P.DEFAULT_CONFIG, choices=CONFIG_NAMES,
                    help="cấu hình truy hồi (mặc định B1f; B3 chỉ khi chọn rõ)")
    ap.add_argument("--claude", action="store_true", help="trả lời bằng Claude (gửi mã truy hồi ra ngoài)")
    ap.add_argument("--model", default=None,
                    help="tên mô hình Claude (bắt buộc với --claude; hoặc EXP_CLAUDE_MODEL)")
    ap.add_argument("--user", default=None, help="mã người dùng (bút danh) U1, U2, ... (hoặc EXP_PILOT_USER)")
    ap.add_argument("--log", default=str(P.LOG_PATH), help="tệp nhật ký JSONL (hoặc EXP_PILOT_LOG)")
    ap.add_argument("--no-log", action="store_true", help="không ghi nhật ký")
    ap.add_argument("--log-answer", action="store_true",
                    help="ghi cả câu trả lời vào nhật ký (có thể chứa trích mã; mặc định chỉ ghi độ dài + hash)")
    ap.add_argument("--rate", action="store_true",
                    help="hỏi đánh giá sau câu trả lời (chế độ tương tác luôn hỏi)")
    ap.add_argument("question", nargs="*")
    a = ap.parse_args(argv)
    try:
        user = P.check_user(a.user) if a.user else P.default_user()
    except ValueError as e:
        sys.exit(str(e))
    global CLAUDE_MODEL
    if a.model:
        CLAUDE_MODEL = a.model
    if a.claude:
        try:
            require_claude_model()
        except RuntimeError as e:
            sys.exit(str(e))
    log_path = None if a.no_log else a.log
    interactive = not a.question

    def one(q: str) -> bool:
        try:
            res = ask(q, a.config, a.claude, user=user, log_path=log_path, log_answer=a.log_answer)
        except Exception as e:                    # retrieval/LLM errors are logged; do not end the session
            print(f"\n[lỗi] {type(e).__name__}: {e}")
            return False
        if a.rate or interactive:
            rate_interactive(res["turn_id"], user=user, log_path=log_path)
        return True

    if not interactive:
        if not one(" ".join(a.question)):
            sys.exit(1)
        return
    try:
        while q := input("\nQuestion (empty to quit): ").strip():
            one(q)
    except (EOFError, KeyboardInterrupt):
        pass


if __name__ == "__main__":
    main()
