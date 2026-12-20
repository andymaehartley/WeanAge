"""Local web server: serves the interface and answers its requests with api.py. Start with `weanage`."""
import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .api import Reply, handle

STATIC = Path(__file__).parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8"}


class Handler(BaseHTTPRequestHandler):
    def _send(self, r: Reply):
        self.send_response(r.status)
        self.send_header("Content-Type", r.ctype)
        self.send_header("Content-Length", str(len(r.body)))
        if r.filename:
            self.send_header("Content-Disposition", f'attachment; filename="{r.filename}"')
        self.end_headers()
        self.wfile.write(r.body)

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._send(handle(self.path, None))
        name = "index.html" if self.path in ("/", "/index.html") else self.path.lstrip("/")
        f = STATIC / name
        if f.parent != STATIC or not f.is_file():
            return self._send(Reply(404, "text/plain", b"Not found"))
        self._send(Reply(200, TYPES.get(f.suffix, "application/octet-stream"), f.read_bytes()))

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        except (ValueError, TypeError):
            return self._send(Reply(400, "application/json", b'{"error": "The request was not valid JSON"}'))
        self._send(handle(self.path, body))

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description="Run WeanAge in your browser")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"WeanAge is running at {url}  (press Ctrl+C to stop)")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
