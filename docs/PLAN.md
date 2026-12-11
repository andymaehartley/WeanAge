# WeanAge Tooth Calculation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild WeanAge's cattle tooth workflow to the agreed design: cusp, cervix and apex age model, wear correction, reference-age probabilities, method comparison, known-age check, and the one-window interface from `mockup.html`.

**Architecture:** Pure Python functions for each calculation (age model, wear, references, methods, validation, import), each in its own module under `src/weanage/tooth/` and tested with pytest. The interface is `mockup.html` turned into the real front end, talking to the engine through whatever mechanism WeanAge 0.3.0 already uses (found in Task 0). Existing fitting and draw code is reused, not rewritten.

**Tech Stack:** Python 3 (version per existing `pyproject.toml`), pytest, numpy, openpyxl (only if not already a dependency, ask first), HTML, CSS, JavaScript, Playwright for interface tests.

**Spec:** `DESIGN.md` (same folder). Read it and `mockup.html` before any task.

## Global Constraints

* Never run `git commit` or `git push`. The owner makes every commit. Each "Hand off" step below means: stop, summarise what changed and list the files, and suggest a commit message for the owner to use.
* No "Co-Authored-By" line in any commit message.
* Every literature value carries its status in a code comment: `# verified: <source>`, `# derived: <how>` or `# unverified: <source>`.
* Fail fast: missing inputs raise `ValueError` with a message a user can act on. No silent defaults.
* User-facing text: no semicolons, no em dashes, "and" never "&".
* Interface matches `mockup.html` exactly at widths above 820 px, with no page scroll.
* Cattle M1, M2 and M3 only. Other species and teeth must raise `ValueError("No growth table for <species> <tooth>")`.

## Review Focus

1. A semicolon-separated file with decimal commas (`8,1`) must import with the same values as the comma and point version. Test in Task 5.
2. An individual with no age at death must block Results with a message, never fall back to zero wear. Test in Task 2.
3. Positions measured from the cervix or the apex must give the same ages as the same slices measured from the cusp. Test in Task 1.
4. Adding a tooth whose specimen ID already exists must replace it, not duplicate it, in both import and hand entry. Test in Task 7.
5. A death age earlier than eruption must give zero wear, not negative wear. Test in Task 2.

---

### Task 0: Map the existing code (no code changes)

**Files:** Create `docs/superpowers/notes/2026-12-06-codebase-map.md`.

- [ ] **Step 1:** Read `pyproject.toml`, `DENTINE_WEANING.md`, `METHODS.md` and the package tree. Record: Python version, test command, where the five curve models live and their call signatures, how draws and intervals are produced, how the browser interface reaches the engine, how reports and exports are written, and which dependencies exist (numpy, openpyxl, playwright).
- [ ] **Step 2:** Run the existing test suite. Record the command and the pass count.
- [ ] **Step 3:** Write the note. List any place where `DESIGN.md` conflicts with existing behaviour, and stop for the owner's decision on each before Task 1.

### Task 1: Growth table and slice ages

**Files:** Create `src/weanage/tooth/age_model.py`, `tests/tooth/test_age_model.py`.

**Interfaces:**
- Produces: `BROWN_1960: dict[str, ToothSchedule]`, `ToothSchedule(crown_start: float, crown_complete: float, root_complete: float)`, `slice_ages(tooth: str, positions_mm: list[float], position_from: str, cervix_mm: float | None, total_mm: float, status: str, wear_mm: float, age_at_death: float | None) -> list[float | None]`.

Values (months, midpoints of Brown's ranges):
* M1: crown_start −1.25 (`# derived: Brown 1960 text, one third of crown formed at birth, complete at 2.5`), crown_complete 2.5, root_complete 13.
* M2: 1, 12.5, 24.5. M3: 9.5, 23.5, 38. All `# verified: Brown et al. 1960 Table 4`.

Mapping, with wear `h` mm lost from the cusp and the cervix at `c` mm from the surviving cusp:
* Crown (position from cusp `p ≤ c`): `crown_start + (p + h) / (c + h) * (crown_complete − crown_start)`.
* Root (`p > c`): `crown_complete + (p − c) / (total − c) * (end − crown_complete)`, where `end` is `root_complete` for `complete` and `age_at_death` for `forming at death`.
* `root truncated`: root positions return `None`. `cusp missing`: positions converted to "from cusp" using `c` from the cervix side, `h` unknown, so crown slices return `None` unless the owner decides otherwise (ask in Task 0 note). `fragment`: raise `ValueError` unless a known anchor is supplied (out of scope, raise).
* `position_from` cervix or apex: convert to from-cusp first (`c − x` above the cervix, `c + x` below, `total − x` from apex).

- [ ] **Step 1: Write failing tests**

```python
def test_m2_crown_ends():  # no wear
    a = slice_ages("M2", [0, 16], "cusp", 16, 38, "complete", 0, 22)
    assert a == pytest.approx([1.0, 12.5])
def test_m2_root_middle():
    assert slice_ages("M2", [27], "cusp", 16, 38, "complete", 0, 22)[0] == pytest.approx(18.5)
def test_wear_shifts_crown():
    assert slice_ages("M2", [0], "cusp", 16, 38, "complete", 2, 22)[0] == pytest.approx(2.2777778)
def test_m1_birth_offset():
    assert slice_ages("M1", [0], "cusp", 9, 26, "complete", 0, 22)[0] == pytest.approx(-1.25)
def test_truncated_root_undated():
    assert slice_ages("M3", [20], "cusp", 18, 24, "root truncated", 0, 22) == [None]
def test_forming_uses_death_age():
    assert slice_ages("M3", [24], "cusp", 18, 24, "forming at death", 0, 30)[0] == pytest.approx(30)
def test_from_cervix_and_apex_match_cusp():  # Review Focus 3
    cusp = slice_ages("M2", [4, 27], "cusp", 16, 38, "complete", 0, 22)
    assert slice_ages("M2", [12, -11], "cervix", 16, 38, "complete", 0, 22) == pytest.approx(cusp)
    assert slice_ages("M2", [34, 11], "apex", 16, 38, "complete", 0, 22) == pytest.approx(cusp)
def test_unknown_tooth_fails():
    with pytest.raises(ValueError, match="No growth table for cattle P2"):
        slice_ages("P2", [0], "cusp", 5, 10, "complete", 0, 22)
```

Sign convention for "from cervix": positive toward the cusp, negative toward the apex. Write it in the docstring.

- [ ] **Step 2:** Run `pytest tests/tooth/test_age_model.py -v`. Expect import errors.
- [ ] **Step 3:** Implement in `age_model.py`.
- [ ] **Step 4:** Run again. Expect all pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: Brown 1960 crown and root age model`.

### Task 2: Wear correction

**Files:** Create `src/weanage/tooth/wear.py`, `tests/tooth/test_wear.py`.

**Interfaces:**
- Consumes: nothing.
- Produces: `gaastra_loss(tooth: str, age_at_death: float, m: dict[str, float]) -> float`, `linear_loss(tooth: str, age_at_death: float, rate_mm_per_year: float = 1.75) -> float`, `GAASTRA: dict[str, tuple[float, float]]` (baseline mm, root formation months), `ERUPTION: dict[str, float]`.

Values:
* `GAASTRA`: M1 (52, 6), M2 (62, 18) `# verified: Gaastra 2016 Tables 1, 9, 13. M2 62 derived: reproduces his Table 14 ages`. M3 (65.5, 26) `# verified: range 64 to 67`.
* Default `m`: M1 180, M2 168 `# derived: back-calculated from Gaastra 2016 Tables 9, 10, 13, 14`. M3 has no default.
* Gaastra surviving height `CH = CH0 ** (1 − (age − ERF) / M)` for `age > ERF`, else `CH0`. Loss `CH0 − CH`.
* M3 under Gaastra: Klein et al. 1983 formula is not verified. Raise `ValueError("M3 wear needs the Klein et al. 1983 parameter")` until the owner supplies the formula and value.
* `ERUPTION`: M1 5, M2 15.5, M3 25.5 `# verified: Jones and Sadler 2012b Table 8 midpoints`. Linear loss `rate × max(0, age − eruption) / 12`, rate `# unverified: Cornevin and Lesbre 1894 as cited by Jones and Sadler 2012a`.
* Draws (Task 4) sample rate uniformly in 1.5 to 2.0, eruption uniformly in each Jones and Sadler range, M3 baseline uniformly in 64 to 67.

- [ ] **Step 1: Write failing tests**

```python
def test_gaastra_m1_at_22_months():
    assert gaastra_loss("M1", 22, {"M1": 180, "M2": 168}) == pytest.approx(15.401, abs=1e-3)
def test_gaastra_m2_at_22_months():
    assert gaastra_loss("M2", 22, {"M1": 180, "M2": 168}) == pytest.approx(5.803, abs=1e-3)
def test_no_wear_before_roots_form():  # Review Focus 5
    assert gaastra_loss("M1", 6, {"M1": 180}) == 0
    assert linear_loss("M3", 20) == 0
def test_linear_m1():
    assert linear_loss("M1", 22) == pytest.approx(2.4791667)
def test_m3_gaastra_blocked():
    with pytest.raises(ValueError, match="Klein et al. 1983"):
        gaastra_loss("M3", 30, {"M1": 180, "M2": 168})
def test_missing_age_at_death_blocks():  # Review Focus 2
    with pytest.raises(ValueError, match="age at death"):
        linear_loss("M1", None)
```

- [ ] **Step 2:** Run `pytest tests/tooth/test_wear.py -v`. Expect failures.
- [ ] **Step 3:** Implement in `wear.py`.
- [ ] **Step 4:** Run again. Expect all pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: Gaastra and linear wear correction`.

### Task 3: Reference ages and probabilities

**Files:** Create `src/weanage/tooth/references.py`, `tests/tooth/test_references.py`.

**Interfaces:**
- Produces: `Reference(name: str, kind: str, low: float, high: float, milestone: str, status: str)`, `DEFAULT_REFERENCES: list[Reference]`, `natural_range(sex: str) -> tuple[float, float]`, `p_earlier(draws: Sequence[float], low: float, high: float) -> float`.

Values:
* Balasse et al. 2001: kind "Managed separation", 9 to 10, milestone "completion", status "verified".
* Reinhardt and Reinhardt 1981: kind "Natural", range from `natural_range`, milestone "completion", status "unverified". `natural_range("unknown") == (8.8, 11.3)`, `"female" == (8.8, 8.8)`, `"male" == (11.3, 11.3)`.
* `p_earlier` = mean over draws of `clip((high − c) / (high − low), 0, 1)`, and for `low == high` the mean of `c < low`. The reference is treated as uniform over its range.

- [ ] **Step 1: Write failing tests**

```python
def test_p_earlier_range():
    assert p_earlier([9.5, 10.5], 9, 10) == pytest.approx(0.25)
def test_p_earlier_point():
    assert p_earlier([8, 9, 10, 12], 11.3, 11.3) == pytest.approx(0.75)
def test_unknown_sex_pools():
    assert natural_range("unknown") == (8.8, 11.3)
def test_bad_sex_fails():
    with pytest.raises(ValueError):
        natural_range("castrate")
```

- [ ] **Step 2:** Run, expect failures. **Step 3:** Implement. **Step 4:** Run, expect pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: reference weaning ages and probabilities`.

### Task 4: Run the five methods on one individual

**Files:** Create `src/weanage/tooth/analysis.py`, `tests/tooth/test_analysis.py`. Reuse the fitters and draw code found in Task 0.

**Interfaces:**
- Consumes: Tasks 1 to 3, existing fitters.
- Produces: `MethodResult(name: str, midpoint: float | None, completion: float | None, low: float | None, high: float | None, completion_draws: list[float])`, `analyse_individual(teeth: list[ToothInput], settings: Settings) -> IndividualResult` with fields `methods: list[MethodResult]`, `headline: MethodResult` (logistic), `probabilities: dict[str, float]`, `spread: tuple[float, float]` (lowest and highest completion across methods that report one), `warnings: list[str]`, `notes: list[str]`.
- `ToothInput` and `Settings` are dataclasses holding exactly the fields in DESIGN.md sections 7.1 and 7.2.

Rules:
* Each draw applies one shared age shift `N(0, age_sd)` to every slice of the individual, plus wear and eruption sampled as in Task 2.
* Methods: logistic, piecewise linear, exponential, two-phase, elbow. Logistic is required. Use 1000 covariance draws (existing code).
* Warnings: approximate growth table (always), each reference with status "unverified", development mismatch (an M3 with dated or undated root slices and `age_at_death` below 23.5), known-age set from one farm (when Task 6 runs).

- [ ] **Step 1: Write failing tests** using a synthetic individual built from a logistic curve with midpoint 9.3, slope 0.6, plateau 5.6, drop 2.6 (as in the mock-up) and no noise:

```python
def test_logistic_recovers_midpoint():
    r = analyse_individual(synthetic_individual(), default_settings(age_sd=0.0001))
    assert r.headline.midpoint == pytest.approx(9.3, abs=0.2)
def test_spread_covers_all_methods():
    r = analyse_individual(synthetic_individual(), default_settings())
    done = [m.completion for m in r.methods if m.completion is not None]
    assert r.spread == (min(done), max(done))
def test_m3_root_in_young_animal_warns():
    r = analyse_individual(synthetic_individual(age_at_death=22), default_settings())
    assert any("M3 root" in w for w in r.warnings)
```

- [ ] **Step 2:** Run, expect failures. **Step 3:** Implement. **Step 4:** Run, expect pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: method comparison for one individual`.

### Task 5: Spreadsheet import and template

**Files:** Create `src/weanage/tooth/io.py`, `tests/tooth/test_io.py`, `tests/data/semicolon_comma.csv`, `tests/data/comma_point.csv`. Modify or replace the existing template under `src/weanage/data/templates/`.

**Interfaces:**
- Produces: `read_table(path: Path) -> tuple[list[str], list[list[str]]]`, `detect_format(text: str) -> tuple[str, str]` (separator, decimal mark), `apply_mapping(headings, rows, mapping: dict[str, str]) -> list[ToothInput]`, `write_template(path: Path) -> None`.

Rules:
* Separator detected among `,`, `;`, tab with `csv.Sniffer`. Decimal comma when the separator is `;` and numeric cells match `^-?\d+,\d+$`.
* Required columns as DESIGN.md 7.1. A missing required column raises `ValueError` naming it. Each bad row is reported with its row number, not skipped.
* Template: one .xlsx, a "Data" sheet with required columns first and marked "(required)" in a second header row, and a "Columns" sheet explaining each.

- [ ] **Step 1: Write failing tests**

```python
def test_semicolon_and_decimal_comma_match():  # Review Focus 1
    a = apply_mapping(*read_table(DATA / "semicolon_comma.csv"), IDENTITY)
    b = apply_mapping(*read_table(DATA / "comma_point.csv"), IDENTITY)
    assert a == b
def test_missing_required_column_named():
    with pytest.raises(ValueError, match="d15N"):
        apply_mapping(["specimen_id"], [["X"]], IDENTITY)
def test_template_has_required_first(tmp_path):
    write_template(tmp_path / "t.xlsx")
    ws = openpyxl.load_workbook(tmp_path / "t.xlsx")["Data"]
    assert [c.value for c in ws[1]][:7] == ["specimen_id", "species", "tooth", "tooth_status", "position", "position_from", "d15N"]
```

- [ ] **Step 2:** Run, expect failures. **Step 3:** Implement. **Step 4:** Run, expect pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: tooth data import and template`.

### Task 6: Known-age check

**Files:** Create `src/weanage/tooth/validation.py`, `tests/tooth/test_validation.py`.

**Interfaces:**
- Consumes: `analyse_individual` (Task 4).
- Produces: `KnownAgeAnimal(spec: str, known_low: float, known_high: float, slices: list[tuple[float, float]])` (age in months, δ15N), `check_methods(animals: list[KnownAgeAnimal], settings: Settings) -> dict[str, tuple[float, float]]` mapping method name to (mean absolute error, mean bias), each against the midpoint of the known range.

Rules:
* Known-age animals carry ages directly, so no growth table is involved.
* The Balasse et al. 2001 steers are **not** shipped in this task. Converting their 4 mm sections to ages needs the owner's approval of a method. Write a short proposal in the codebase note and stop for a decision. Ship the data in a follow-up task only after approval, with the citation in the file header.

- [ ] **Step 1: Write failing tests** with two synthetic animals of known completion 10.0 and 11.0 (curves as in Task 4):

```python
def test_error_and_bias():
    out = check_methods(two_synthetic_animals(), default_settings(age_sd=0.0001))
    err, bias = out["Logistic"]
    assert err == pytest.approx(abs(bias), abs=0.3)
    assert err < 0.5
```

- [ ] **Step 2:** Run, expect failures. **Step 3:** Implement. **Step 4:** Run, expect pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: known-age check for each method`.

### Task 7: Interface

**Files:** Replace the existing tooth interface with `src/weanage/web/tooth.html` (from `mockup.html`), split its script into `src/weanage/web/tooth.js`. Create `tests/web/test_tooth_ui.py` (Playwright).

**Interfaces:**
- Consumes: every engine function above, through the mechanism recorded in Task 0.
- Produces: the three-step interface. Remove all simulated values and "Mock-up:" messages. Keep markup, CSS and copy otherwise unchanged.

Rules:
* Results stays locked while any of these hold, with the status bar saying why: no teeth, an individual without age at death, Gaastra wear with any empty parameter for a tooth present.
* Column matches are remembered in `localStorage` keyed by the file's headings joined with a newline, inside try and catch.
* Hand entry and import both replace a tooth with the same specimen ID.

- [ ] **Step 1: Write failing tests**

```python
def test_no_page_scroll(page):           # 1366 x 768, each step
    assert page.evaluate("document.documentElement.scrollHeight") == 768
def test_required_fields_inline(page):
    page.click("#tabMan"); page.click("#addTooth")
    assert page.locator(".ferr").count() == 5   # specimen ID, species, tooth, status, position from
def test_same_specimen_replaces(page):   # Review Focus 4
    add_tooth(page, "T1", "M2"); add_tooth(page, "T1", "M3")
    assert page.locator("#specTable tbody tr").count() == 1
def test_results_locked_without_death_age(page):
    load_file(page, "no_death_age.csv"); page.click("#next")
    assert page.locator("#next").is_disabled()
    assert "age at death" in page.inner_text("#stat")
def test_dark_mode_remembered(page):
    page.check("#dark"); page.reload()
    assert page.get_attribute("html", "data-theme") == "dark"
```

- [ ] **Step 2:** Run `pytest tests/web -v`, expect failures. **Step 3:** Implement. **Step 4:** Run, expect pass, and compare screenshots at 1366 × 768 against `mockup.html` with the example loaded (differences only in numbers).
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: tooth interface`.

### Task 8: Report, estimates and project file

**Files:** Modify the existing report and export modules found in Task 0. Test: `tests/tooth/test_exports.py`.

**Interfaces:**
- Consumes: `IndividualResult`, `Settings`.
- Produces: report HTML containing Tables 1 to 3, Figures 1 and 2, warnings, notes, every setting, a methods paragraph and references. Estimates CSV with one row per individual and method: `individual_id, method, midpoint, completion, low, high, error, bias, p_<reference>`. Project file round-trips data, settings and results.

- [ ] **Step 1: Write failing tests**

```python
def test_report_lists_status_of_values(tmp_path):
    html = write_report(result, settings, tmp_path / "r.html").read_text()
    assert "derived" in html and "unverified" in html and "Brown et al. 1960" in html
def test_project_round_trip(tmp_path):
    save_project(tmp_path / "p.weanage", data, settings, result)
    assert load_project(tmp_path / "p.weanage") == (data, settings, result)
```

- [ ] **Step 2:** Run, expect failures. **Step 3:** Implement. **Step 4:** Run the full suite, expect all pass.
- [ ] **Step 5: Hand off** to the owner to commit. Suggested message: `feat: tooth report and exports`.
