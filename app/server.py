"""
GymIQ Pipeline · minimal local server.

- GET *           → serves static files from ./
- POST /api/request → appends JSON event to ./inbox.jsonl
- POST /api/reset   → truncates inbox + resets state.json to idle

The orchestrator (Claude via MCP) tails inbox.jsonl, processes events,
and writes back to state.json + drops media into ./assets/.
"""
from __future__ import annotations

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INBOX = ROOT / "inbox.jsonl"
STATE = ROOT / "state.json"
PORT = int(os.environ.get("PORT", "8765"))

IDLE_STATE = {
    "exercise": None,
    "stage": "idle",
    "stages": {
        "kinesiology": {"status": "pending", "content": None, "feedback": []},
        "images": {"status": "pending", "frames": {"start": None, "mid": None, "end": None}, "feedback": []},
        "video": {"status": "pending", "url": None, "feedback": []},
    },
    "log": [],
    "updated_at": None,
}


def _serve_static(handler: BaseHTTPRequestHandler) -> None:
    """Resolve static files relative to ROOT; reject path traversal."""
    rel = handler.path.split("?", 1)[0].lstrip("/")
    if rel in ("", "index"):
        rel = "index.html"
    target = (ROOT / rel).resolve()
    try:
        target.relative_to(ROOT)
    except ValueError:
        handler.send_error(403, "forbidden")
        return
    if not target.exists() or not target.is_file():
        handler.send_error(404, "not found")
        return

    ext = target.suffix.lower()
    mime = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".mp4": "video/mp4", ".webm": "video/webm",
        ".svg": "image/svg+xml",
    }.get(ext, "application/octet-stream")

    data = target.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", mime)
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(data)


def _read_body(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if length <= 0 or length > 64 * 1024:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return {}


def _json_response(handler: BaseHTTPRequestHandler, status: int, body: dict) -> None:
    payload = json.dumps(body).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))

    def do_GET(self):  # noqa: N802
        _serve_static(self)

    def do_POST(self):  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/api/request":
            body = _read_body(self)
            kind = str(body.get("kind", ""))[:32]
            if not kind:
                return _json_response(self, 400, {"error": "missing kind"})
            event = {
                "id": f"{int(time.time() * 1000)}-{os.getpid()}",
                "ts": time.time(),
                "kind": kind,
                "payload": body.get("payload") or {},
            }
            with INBOX.open("a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
            return _json_response(self, 200, {"ok": True, "id": event["id"]})

        if path == "/api/reset":
            INBOX.write_text("", encoding="utf-8")
            state = dict(IDLE_STATE)
            state["updated_at"] = time.time()
            STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            return _json_response(self, 200, {"ok": True})

        return _json_response(self, 404, {"error": "not found"})


def main() -> None:
    INBOX.touch(exist_ok=True)
    if not STATE.exists():
        STATE.write_text(json.dumps(IDLE_STATE, ensure_ascii=False, indent=2), encoding="utf-8")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    sys.stderr.write(f"GymIQ server · http://127.0.0.1:{PORT}\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("\nshutting down\n")


if __name__ == "__main__":
    main()
