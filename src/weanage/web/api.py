"""Every request the interface makes, as plain Python.

The local server (server.py) answers these over HTTP. The GitHub Pages version runs the
same functions inside the browser with Pyodide (static/worker.js), through handle_json.
"""
import base64
import json
import tempfile
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from ..tooth import exports, io
from ..tooth.analysis import analyse_individual
from ..tooth.data import settings_from_dict, tooth_from_dict, tooth_to_dict
from ..tooth.example import simulated_example
from ..tooth.validation import KnownAgeAnimal, check_methods, read_known_age_csv

JSON = "application/json"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@dataclass
class Reply:
    status: int
    ctype: str
    body: bytes
    filename: str | None = None


def _json(obj, status: int = 200) -> Reply:
    return Reply(status, JSON, json.dumps(obj, ensure_ascii=False).encode("utf-8"))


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


def handle(path: str, body: dict | None) -> Reply:
    """Answer one request. body is None for the two read-only requests."""
    try:
        if path == "/api/template":
            return Reply(200, XLSX, template_bytes(), "weanage_template.xlsx")
        if path == "/api/example":
            return _json({"teeth": [tooth_to_dict(t) for t in simulated_example()]})
        if body is None:
            return _json({"error": "Unknown request"}, 404)
        if path in JSON_ROUTES:
            return _json(JSON_ROUTES[path](body))
        settings = settings_from_dict(body["settings"])
        if path == "/api/report":
            html = exports.report_html(body["results"], settings, body.get("validation", {}), body.get("figures", {}))
            return Reply(200, "text/html; charset=utf-8", html.encode("utf-8"), "weanage_report.html")
        if path == "/api/estimates":
            csv = exports.estimates_csv(body["results"], body.get("validation", {}))
            return Reply(200, "text/csv; charset=utf-8", csv.encode("utf-8"), "weanage_estimates.csv")
        if path == "/api/project":
            teeth = [tooth_from_dict(t) for t in body["teeth"]]
            data = json.dumps(exports.project_dict(teeth, settings), ensure_ascii=False).encode("utf-8")
            return Reply(200, JSON, data, "project.weanage")
        return _json({"error": "Unknown request"}, 404)
    except (ValueError, KeyError, TypeError) as e:
        return _json({"error": str(e)}, 400)


def handle_json(path: str, body_json: str | None = None) -> str:
    """handle() for the browser version: JSON in, JSON out, with the reply body in base64."""
    r = handle(path, None if body_json is None else json.loads(body_json))
    return json.dumps({"status": r.status, "ctype": r.ctype, "filename": r.filename,
                       "body": base64.b64encode(r.body).decode("ascii")})
