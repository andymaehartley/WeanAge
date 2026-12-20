"""The local server's API, called over HTTP as the interface does."""
import base64
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from weanage.web.server import Handler

SETTINGS = {"wear": "linear", "n_age_draws": 10, "n_param_draws": 2}


@pytest.fixture(scope="module")
def url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def call(url, path, body=None):
    req = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_page_and_script_served(url):
    assert call(url, "/")[0] == 200 and call(url, "/app.js")[0] == 200


def test_template_is_xlsx(url):
    status, body = call(url, "/api/template")
    assert status == 200 and body[:2] == b"PK"


def test_example_then_analyse(url):
    teeth = json.loads(call(url, "/api/example")[1])["teeth"]
    status, body = call(url, "/api/analyse", {"teeth": teeth, "settings": SETTINGS})
    res = json.loads(body)["results"][0]
    assert status == 200 and res["individual"] == "SIC01" and len(res["methods"]) == 5


def test_missing_death_age_is_an_error(url):
    teeth = json.loads(call(url, "/api/example")[1])["teeth"]
    for t in teeth:
        t["age_at_death"] = None
    status, body = call(url, "/api/analyse", {"teeth": teeth, "settings": SETTINGS})
    assert status == 400 and "age at death" in json.loads(body)["error"]


def test_import_suggests_then_applies_mapping(url):
    csv = ("specimen_id;species;tooth;tooth_status;position;position_from;slice_width_mm;age_at_death_months;"
           "cervix_position;d15N\nA;cattle;M2;complete;1;cusp;1;22;16;8,1\n")
    body = {"name": "a.csv", "data": base64.b64encode(csv.encode()).decode()}
    info = json.loads(call(url, "/api/import", body)[1])
    assert info["separator"] == ";" and info["decimal"] == ","
    teeth = json.loads(call(url, "/api/import", {**body, "mapping": info["mapping"]})[1])["teeth"]
    assert teeth[0]["slices"][0]["d15N"] == 8.1


def test_wrong_file_type_rejected(url):
    status, body = call(url, "/api/import", {"name": "a.txt", "data": ""})
    assert status == 400 and ".csv or .xlsx" in json.loads(body)["error"]


def test_handle_json_matches_http(url):
    import base64
    from weanage.web.api import handle_json
    out = json.loads(handle_json("/api/example", None))
    teeth = json.loads(base64.b64decode(out["body"]))["teeth"]
    assert out["status"] == 200 and teeth == json.loads(call(url, "/api/example")[1])["teeth"]


def test_handle_json_reports_errors():
    from weanage.web.api import handle_json
    out = json.loads(handle_json("/api/analyse", json.dumps({"teeth": [], "settings": {"nonsense": 1}})))
    assert out["status"] == 400
