# WeanAge 2.0

Estimates weaning age in cattle from incremental dentine collagen δ15N. Slices from M1, M2 and M3 are dated with the Brown et al. 1960 molar schedule, corrected for crown wear, fitted with five weaning-curve methods, and compared with reference weaning ages.

Status: in development. Several values are derived or unverified (listed in every report). Results are not ready for publication until those are checked.

## Install and run

Needs Python 3.11 or newer.

```bash
pip install -e .
```

```bash
weanage
```

This opens WeanAge in your browser at http://127.0.0.1:8765/. Everything runs on your own computer. Use `weanage --port 9000` for another port, or `weanage --no-browser` to open the page yourself.

## Using it

1. **Data.** Drop a .csv or .xlsx file, or enter a tooth by hand. Download the template to see the columns. Each individual needs an age at death.
2. **Settings.** Age model, wear correction, reference ages, methods to compare and an optional known-age set.
3. **Results.** Weaning milestones, probabilities against the reference ages, the method comparison, figures and exports (report, estimates CSV, project file).

## Tests

```bash
pip install -e ".[test]"
```

```bash
pytest
```

The browser tests in `tests/web/test_ui.py` run only when the Python Playwright package is installed. Set `WEANAGE_CHROMIUM` to a Chromium executable if Playwright's own browser is not installed.

## Layout

* `src/weanage/tooth/` the engine: `age_model.py`, `wear.py`, `references.py`, `models.py`, `analysis.py`, `validation.py`, `io.py`, `exports.py`, `example.py`
* `src/weanage/web/` the local server and the interface (`static/index.html`, `static/app.js`)
* `docs/` the design, the build plan and the interface mock-up
