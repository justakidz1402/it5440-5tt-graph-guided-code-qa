"""Minimal local web page for the HAFC pilot: ask, read the evidence and answer, rate.

    python pilot_web.py --user U3                 # http://127.0.0.1:8765 , Ollama only, config B1f
    python pilot_web.py --user U3 --config B3     # B3 only when chosen explicitly
    python pilot_web.py --user U3 --allow-claude --model MODEL  # also offer Claude (sends code out)
    python pilot_web.py --port 8800 --log D:/pilot/u3.jsonl

Standard library only. It calls the same core as ask.py (pilot.answer_question /
pilot.rate_turn), so the page and the CLI write the same JSONL log. The server listens on
127.0.0.1 only; every API call must carry the per-start token embedded in the page, and
the Host header must be local, so other web sites open in the same browser cannot use it.
One question is answered at a time.
"""
from __future__ import annotations

import argparse
import json
import secrets
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pilot as P

CONFIG_NAMES = ("B1f", "B3", "B1", "B0", "B2")
MAX_BODY = 64 * 1024

PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hỏi mã nguồn – pilot</title>
<style>
 body{font:15px/1.5 system-ui,sans-serif;max-width:920px;margin:24px auto;padding:0 16px;color:#1d1d1f}
 h1{font-size:20px;margin:0 0 4px} .muted{color:#666;font-size:13px}
 textarea{width:100%;min-height:80px;font:inherit;padding:8px;box-sizing:border-box}
 .row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:8px 0}
 button{font:inherit;padding:6px 14px;cursor:pointer} button[disabled]{opacity:.5;cursor:wait}
 #ev li{font-family:ui-monospace,Consolas,monospace;font-size:13px}
 #answer{white-space:pre-wrap;border:1px solid #ddd;border-radius:6px;padding:12px;background:#fafafa}
 fieldset{border:1px solid #ddd;border-radius:6px;margin-top:16px} legend{font-weight:600}
 .warn{color:#a40000} .ok{color:#0a6b0a}
</style></head><body>
<h1>Hỏi mã nguồn (pilot)</h1>
<div class="muted">Người dùng: <b id="user"></b> · nhật ký: <span id="log"></span> · <span id="mode"></span></div>
<div class="row"><textarea id="q" placeholder="Câu hỏi về mã (giữ tên hàm/lớp tiếng Anh nếu biết)"></textarea></div>
<div class="row">
 <label>Cấu hình <select id="cfg"></select></label>
 <label id="claudeBox" hidden><input type="checkbox" id="claude"> Trả lời bằng Claude (gửi đoạn mã truy hồi ra ngoài)</label>
 <button id="go">Hỏi</button> <span id="status" class="muted"></span>
</div>
<section id="out" hidden>
 <h3>Bằng chứng</h3><ol id="ev"></ol>
 <h3>Câu trả lời</h3><div id="answer"></div>
 <div class="muted" id="meta"></div>
 <fieldset><legend>Đánh giá (tuỳ chọn)</legend>
  <div class="row">Đúng không?
   <label><input type="radio" name="corr" value="dung">đúng</label>
   <label><input type="radio" name="corr" value="dung_mot_phan">đúng một phần</label>
   <label><input type="radio" name="corr" value="sai">sai</label>
   <label><input type="radio" name="corr" value="gay_hieu_lam">gây hiểu lầm</label>
   <label><input type="radio" name="corr" value="chua_kiem">chưa kiểm</label></div>
  <div class="row">Hữu ích:
   <label><input type="radio" name="useful" value="0">0</label>
   <label><input type="radio" name="useful" value="1">1</label>
   <label><input type="radio" name="useful" value="2">2</label></div>
  <div class="row">Tiết kiệm thời gian?
   <label><input type="radio" name="saved" value="co">có</label>
   <label><input type="radio" name="saved" value="khong">không</label>
   <label><input type="radio" name="saved" value="khong_ro">không rõ</label>
   <label>ước lượng <input type="number" id="mins" min="0" max="480" step="1" style="width:70px"> phút</label></div>
  <div class="row"><input id="note" style="flex:1" maxlength="2000" placeholder="Ghi chú (không dán mã nguồn)"></div>
  <button id="rate">Lưu đánh giá</button> <span id="rstatus" class="muted"></span>
 </fieldset>
</section>
<script>
const BOOT = __BOOT__;
const $ = id => document.getElementById(id);
$("user").textContent = BOOT.user; $("log").textContent = BOOT.log;
$("mode").textContent = BOOT.allowClaude ? "có thể dùng Claude" : "chỉ chạy cục bộ (Ollama)";
for (const c of BOOT.configs) { const o = document.createElement("option"); o.textContent = c; $("cfg").append(o); }
$("claudeBox").hidden = !BOOT.allowClaude;
let turnId = null;
async function api(path, body) {
  const r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json", "X-Pilot-Token": BOOT.token},
                               body: JSON.stringify(body)});
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function picked(name) { const e = document.querySelector(`input[name=${name}]:checked`); return e ? e.value : null; }
$("go").onclick = async () => {
  const q = $("q").value.trim(); if (!q) return;
  $("go").disabled = true; $("status").className = "muted"; $("status").textContent = "đang truy hồi và trả lời…";
  try {
    const j = await api("/api/ask", {question: q, config: $("cfg").value, claude: $("claude").checked});
    turnId = j.turn_id; $("ev").replaceChildren();
    for (const e of j.evidence) { const li = document.createElement("li");
      li.textContent = `${e.file}:${e.start}-${e.end}  ${e.symbol}`; $("ev").append(li); }
    $("answer").textContent = j.answer;
    $("meta").textContent = `${j.config} · model ${j.model} · truy hồi ${j.retrieval_s}s · trả lời ${j.answer_s}s · lượt ${j.turn_id}`;
    document.querySelectorAll("fieldset input[type=radio]").forEach(e => e.checked = false);
    $("mins").value = ""; $("note").value = ""; $("rstatus").textContent = "";
    $("out").hidden = false; $("status").textContent = "";
  } catch (e) { $("status").className = "warn"; $("status").textContent = "Lỗi: " + e.message; }
  finally { $("go").disabled = false; }
};
$("rate").onclick = async () => {
  if (!turnId) return;
  const u = picked("useful"), m = $("mins").value;
  try {
    await api("/api/rate", {turn_id: turnId, correctness: picked("corr"), useful: u === null ? null : Number(u),
                            saved_time: picked("saved"), saved_minutes: m === "" ? null : Number(m), note: $("note").value});
    $("rstatus").className = "ok"; $("rstatus").textContent = "đã lưu";
  } catch (e) { $("rstatus").className = "warn"; $("rstatus").textContent = "Lỗi: " + e.message; }
};
</script></body></html>
"""


class PilotApp:
    """State shared by the request handlers. `answer_fn`/`rate_fn` are injectable for tests."""

    def __init__(self, user: str, log_path, allow_claude: bool = False, log_answer: bool = False,
                 answer_fn=None, rate_fn=None, default_config: str = P.DEFAULT_CONFIG):
        if default_config not in CONFIG_NAMES:
            raise ValueError(f"cấu hình không hợp lệ: {default_config!r}")
        self.default_config = default_config
        self.user = P.check_user(user)
        self.log_path = log_path
        self.allow_claude = allow_claude
        self.log_answer = log_answer
        self.token = secrets.token_urlsafe(24)
        self.answer_fn = answer_fn or P.answer_question
        self.rate_fn = rate_fn or P.rate_turn
        self.lock = threading.Lock()

    def page(self) -> bytes:
        boot = {"user": self.user, "log": str(self.log_path), "token": self.token,
                "allowClaude": self.allow_claude,
                "configs": [self.default_config] + [c for c in CONFIG_NAMES if c != self.default_config]}
        # "</" cannot appear inside the inline script
        return PAGE.replace("__BOOT__", json.dumps(boot, ensure_ascii=False).replace("</", "<\\/")).encode("utf-8")

    def ask(self, body: dict) -> dict:
        q = str(body.get("question") or "").strip()
        cfg = body.get("config") or self.default_config
        if not q:
            raise ValueError("câu hỏi rỗng")
        if len(q) > 4000:
            raise ValueError("câu hỏi quá dài")
        if cfg not in CONFIG_NAMES:
            raise ValueError("cấu hình không hợp lệ")
        use_claude = bool(body.get("claude"))
        if use_claude and not self.allow_claude:
            raise PermissionError("Claude chưa được bật (khởi động lại với --allow-claude khi đã có đồng ý của HAFC)")
        with self.lock:
            res = self.answer_fn(q, cfg, use_claude=use_claude, user=self.user,
                                 log_path=self.log_path, log_answer=self.log_answer)
        keys = ("turn_id", "config", "model", "evidence", "retrieval_s", "answer_s", "total_s", "answer")
        return {k: res[k] for k in keys}

    def rate(self, body: dict) -> dict:
        mins = body.get("saved_minutes")
        useful = body.get("useful")
        with self.lock:
            rec = self.rate_fn(str(body.get("turn_id") or ""), user=self.user, log_path=self.log_path,
                               useful=None if useful is None else int(useful),
                               correctness=body.get("correctness") or None,
                               saved_time=body.get("saved_time") or None,
                               saved_minutes=None if mins in (None, "") else float(mins),
                               note=str(body.get("note") or ""))
        return {"ok": True, "turn_id": rec["turn_id"]}


def make_handler(app: PilotApp):
    class Handler(BaseHTTPRequestHandler):
        server_version = "pilot/1"

        def log_message(self, fmt, *args):      # keep questions out of the console log
            pass

        def _send(self, status, body: bytes, ctype: str):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _local_host(self) -> bool:
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
            return host in ("127.0.0.1", "localhost", "::1")

        def do_GET(self):
            if not self._local_host():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "host"})
            if self.path in ("/", "/index.html"):
                return self._send(HTTPStatus.OK, app.page(), "text/html; charset=utf-8")
            self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self):
            if not self._local_host():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "host"})
            if not secrets.compare_digest(self.headers.get("X-Pilot-Token") or "", app.token):
                return self._json(HTTPStatus.FORBIDDEN, {"error": "token"})
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "cần application/json"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if not 0 < n <= MAX_BODY:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "độ dài nội dung không hợp lệ"})
            try:
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                if not isinstance(body, dict):
                    raise ValueError("cần một đối tượng JSON")
                if self.path == "/api/ask":
                    return self._json(HTTPStatus.OK, app.ask(body))
                if self.path == "/api/rate":
                    return self._json(HTTPStatus.OK, app.rate(body))
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            except PermissionError as e:
                return self._json(HTTPStatus.FORBIDDEN, {"error": str(e)})
            except (ValueError, TypeError) as e:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            except Exception as e:              # retrieval / LLM failure: already logged as a turn
                return self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": P.error_label(e)})

    return Handler


def make_server(app: PilotApp, port: int = 8765, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(app))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Giao diện web cục bộ cho pilot HAFC.")
    ap.add_argument("--user", default=None, help="mã người dùng ẩn danh U1, U2, ... (hoặc EXP_PILOT_USER)")
    ap.add_argument("--log", default=str(P.LOG_PATH), help="tệp nhật ký JSONL (hoặc EXP_PILOT_LOG)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--allow-claude", action="store_true",
                    help="cho phép chọn Claude (chỉ khi HAFC đã đồng ý bằng văn bản gửi mã ra ngoài)")
    ap.add_argument("--config", default=P.DEFAULT_CONFIG, choices=CONFIG_NAMES,
                    help="cấu hình mặc định (B1f; B3 chỉ khi chọn rõ)")
    ap.add_argument("--model", default=None,
                    help="tên mô hình Claude (bắt buộc với --allow-claude; hoặc EXP_CLAUDE_MODEL)")
    ap.add_argument("--log-answer", action="store_true", help="ghi cả câu trả lời vào nhật ký")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    if a.model:
        import ask
        ask.CLAUDE_MODEL = a.model
    try:
        if a.allow_claude:
            import ask
            ask.require_claude_model()
        app = PilotApp(a.user or P.default_user(), a.log, allow_claude=a.allow_claude,
                       log_answer=a.log_answer, default_config=a.config)
    except (ValueError, RuntimeError) as e:
        sys.exit(str(e))
    try:
        srv = make_server(app, a.port)
    except OSError as e:
        sys.exit(f"Không mở được cổng {a.port} ({e}); thử --port {a.port + 1} hoặc đóng chương trình đang dùng cổng này")
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"Pilot web: {url}  (người dùng {app.user}, nhật ký {a.log}); Ctrl+C để dừng")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
