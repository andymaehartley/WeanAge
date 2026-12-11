"""Local web server: serves the interface and runs the engine. Start with `python -m weanage`."""
import argparse
import base64
import json
import tempfile
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..tooth import exports, io
from ..tooth.analysis import analyse_individual
from ..tooth.data import settings_from_dict, tooth_from_dict, tooth_to_dict
from ..tooth.example import simulated_example
from ..tooth.validation import KnownAgeAnimal, check_methods, read_known_age_csv

STATIC = Path(__file__).parent / "static"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8"}


def _temp_file(name: str, data_b64: str) -> Path:
    suffix = Path(name).suffix.lower()
    if suffix not in (".csv", ".xlsx", ".weanage", ".json"):
        raise ValueError(f"{name} cannot be read. Use a .csv or .xlsx file")
    f = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    f.write(base64.b64decode(data_b64))
    f.close()
    return Path(f.name)


def api_import(body: dict) -> dict:
    path = _temp_file(body["name"], body["data"])
    try:
        head, rows = io.read_table(path)
        if body.get("mapping") is None:
            fmt = io.detect_format(path.read_text(encoding="utf-8-sig")) if path.suffix == ".csv" else (",", ".")
            return {"headings": head, "first": rows[0], "mapping": io.suggest_mapping(head),
                    "options": ["Ignore", *io.REQUIRED, *io.OPTIONAL], "separator": fmt[0], "decimal": fmt[1]}
        return {"teeth": [tooth_to_dict(t) for t in io.apply_mapping(head, rows, body["mapping"])]}
    finally:
        path.unlink()


def api_known_age(body: dict) -> dict:
    path = _temp_file(body["name"], body["data"])
    try:
        return {"animals": [a.__dict__ for a in read_known_age_csv(path)]}
    finally:
        path.unlink()


def api_analyse(body: dict) -> dict:
    settings = settings_from_dict(body["settings"])
    teeth = [tooth_from_dict(t) for t in body["teeth"]]
    by_ind = OrderedDict()
    for t in teeth:
        by_ind.setdefault(t.individual, []).append(t)
    results = [analyse_individual(ts, settings) for ts in by_ind.values()]
    animals = [KnownAgeAnimal(**a) for a in body.get("known", [])]
    validation = check_methods(animals, settings) if animals else {}
    return {"results": results, "validation": validation}


def api_open_project(body: dict) -> dict:
    teeth, settings = exports.project_from_dict(json.loads(base64.b64decode(body["data"]).decode("utf-8")))
    return {"teeth": [tooth_to_dict(t) for t in teeth], "settings": dict(settings.__dict__, methods=list(settings.methods))}


def template_bytes() -> bytes:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "weanage_template.xlsx"
        io.write_template(p)
        return p.read_bytes()


JSON_ROUTES = {"/api/import": api_import, "/api/known-age": api_known_age, "/api/analyse": api_analyse,
               "/api/open-project": api_open_project}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str, filename: str | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")

    def do_GET(self):
        if self.path == "/api/template":
            return self._send(200, template_bytes(),
                              "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "weanage_template.xlsx")
        if self.path == "/api/example":
            return self._json(200, {"teeth": [tooth_to_dict(t) for t in simulated_example()]})
        name = "index.html" if self.path in ("/", "/index.html") else self.path.lstrip("/")
        f = STATIC / name
        if f.parent != STATIC or not f.is_file():
            return self._send(404, b"Not found", "text/plain")
        self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path in JSON_ROUTES:
                return self._json(200, JSON_ROUTES[self.path](body))
            settings = settings_from_dict(body["settings"])
            if self.path == "/api/report":
                return self._send(200, exports.report_html(body["results"], settings, body.get("validation", {}),
                                                           body.get("figures", {})).encode("utf-8"),
                                  "text/html; charset=utf-8", "weanage_report.html")
            if self.path == "/api/estimates":
                return self._send(200, exports.estimates_csv(body["results"], body.get("validation", {})).encode("utf-8"),
                                  "text/csv; charset=utf-8", "weanage_estimates.csv")
            if self.path == "/api/project":
                teeth = [tooth_from_dict(t) for t in body["teeth"]]
                data = json.dumps(exports.project_dict(teeth, settings), ensure_ascii=False).encode("utf-8")
                return self._send(200, data, "application/json", "project.weanage")
            self._json(404, {"error": "Unknown request"})
        except (ValueError, KeyError, TypeError) as e:
            self._json(400, {"error": str(e)})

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
