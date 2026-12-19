"""Local-only demo server. Run with python app.py."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engine import run

WEB = Path(__file__).resolve().parent / "web"
PORT = 8713
TYPES = {"html": "text/html", "css": "text/css", "js": "text/javascript", "csv": "text/csv"}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        name = urlsplit(self.path).path.removeprefix("/") or "index.html"
        if name not in ['index.html', 'style.css', 'ui.js']:
            return self.send_error(404)
        self.reply(200, (WEB / name).read_bytes(), TYPES[name.split(".")[-1]])

    def do_POST(self):
        if self.path != "/api/run":
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 2_000_000:
                raise ValueError("Provide a JSON request under 2 MB.")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            result = run(payload)
            body = json.dumps(result, allow_nan=False).encode()
        except (TypeError, ValueError, KeyError, OverflowError, RecursionError) as exc:
            self.reply(400, json.dumps({"error": str(exc) or "Check your inputs."}).encode())
            return
        self.reply(200, body)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as server:
        print(f"Open http://127.0.0.1:{PORT}  |  Press Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
