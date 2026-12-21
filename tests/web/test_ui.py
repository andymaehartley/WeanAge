"""Interface checks in a real browser. Needs the Python Playwright package and a Chromium it can launch.
Run with WEANAGE_CHROMIUM=/path/to/chromium if Playwright's own browser is not installed."""
import os
import threading
from http.server import ThreadingHTTPServer

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
from weanage.web.server import Handler  # noqa: E402


@pytest.fixture(scope="module")
def page():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("WEANAGE_CHROMIUM"))
        pg = browser.new_page(viewport={"width": 1366, "height": 768})
        pg.goto(f"http://127.0.0.1:{server.server_port}/")
        yield pg
        browser.close()
    server.shutdown()


def test_no_page_scroll(page):
    assert page.evaluate("document.documentElement.scrollHeight") == 768


def test_required_fields_inline(page):
    page.click("#tabMan")
    page.click("#addTooth")
    assert page.locator(".ferr").count() == 7


def test_same_specimen_replaces(page):
    page.click("#tabImp")
    page.click("#loadExample")
    page.click("#loadExample")
    assert page.locator("#specTable tbody tr").count() == 3


def test_results_open_for_m3_with_gaastra(page):
    page.click("#next")
    assert page.input_value("#mM3") == "150"
    assert page.locator("#next").is_enabled()


def test_results_locked_without_m3(page):
    page.fill("#mM3", "")
    assert page.locator("#next").is_disabled() and "Fill in M for M3" in page.inner_text("#stat")
    page.fill("#mM3", "150")


def test_dark_mode_remembered(page):
    page.check("#dark")
    page.reload()
    assert page.get_attribute("html", "data-theme") == "dark"
