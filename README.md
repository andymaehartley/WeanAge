# WeanAge 2.0

**Weaning age from incremental dentine collagen δ15N in cattle teeth.**

WeanAge turns a δ15N profile from serially sampled molar dentine into a weaning age with an honest interval. It dates each slice from its position on the tooth, corrects for crown wear, fits five weaning-curve methods, shows where they disagree, and gives the probability that weaning ended before a reference age, such as natural weaning or a managed calf separation. Everything runs on your own computer in a web browser.

> **Status: in development.** Treat results as provisional.

## Contents

* [What it does](#what-it-does)
* [Use it online](#use-it-online)
* [Quick start](#quick-start)
* [Preparing your data](#preparing-your-data)
* [How it works](#how-it-works)
* [Sources](#sources)
* [Outputs](#outputs)
* [Limitations](#limitations)
* [For developers](#for-developers)
* [Citing and licence](#citing-and-licence)

## What it does

* **Dates every slice.** Positions on mandibular M1, M2 and M3 are converted to ages at formation with the molar schedule of Brown et al. (1960), crown and root dated separately. Teeth from one animal are joined into one timeline.
* **Corrects for wear.** Crown height lost before death is estimated with the crown height curve of Gaastra (2016) or a linear rate since eruption (Jones and Sadler 2012b).
* **Compares five methods.** Logistic (the headline result), piecewise linear, exponential, two-phase and a WEAN-style elbow. Each reports the midpoint and completion of the δ15N fall.
* **Carries the uncertainty through.** Intervals combine age-model uncertainty, wear and age-at-death ranges, and curve-fit uncertainty.
* **Tests against reference ages.** Gives the probability that weaning was complete before managed separation (Balasse et al. 2001) or natural weaning (Reinhardt et al. 1978).
* **Measures accuracy.** With a set of animals of known weaning age, reports each method's error and bias.
* **Handles real teeth.** Complete teeth, teeth still forming at death, truncated roots and missing cusps.

## Use it online

**https://andymaehartley.github.io/WeanAge2.0/**

Nothing to install. The analysis runs inside your browser with [Pyodide](https://pyodide.org), so your data never leaves your computer. The first visit downloads the Python engine and takes a little while. Later visits are faster. An analysis takes roughly twice as long as in the installed version, and the last decimal place can differ slightly between the two.

## Quick start

Needs Python 3.11 or newer.

```bash
git clone https://github.com/andymaehartley/WeanAge2.0.git
```

```bash
cd WeanAge2.0
```

```bash
python -m venv .venv
```

```bash
.venv/bin/pip install -e .
```

```bash
.venv/bin/weanage
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\weanage` in the last two commands.

WeanAge opens at http://127.0.0.1:8765/. To try it without your own data, click **Load simulated example**. Press Ctrl+C in the terminal to stop it.

The three steps are:

1. **Data.** Drop a .csv or .xlsx file or enter teeth by hand. The column separator and decimal mark are detected automatically, so files with semicolons and decimal commas work.
2. **Settings.** Age model, wear correction, reference ages, methods to compare and an optional known-age set.
3. **Results.** Milestones, probabilities, method comparison, figures and exports.

## Preparing your data

Download the template from the Data step. It has one row per dentine slice and a sheet explaining every column. Column names in your own files can be matched to the template on screen.

**Required columns**

* `specimen_id`: one tooth, for example SIC01-M2
* `species`: cattle
* `tooth`: M1, M2 or M3
* `tooth_status`: see below
* `position`: slice number, or mm from the reference point
* `position_from`: cusp, cervix or apex
* `slice_width_mm`: height of each slice
* `age_at_death_months`: a number or a range such as 20 to 24, the same for every tooth of an individual
* `d15N`: collagen δ15N, ‰ AIR

**Optional columns:** `individual_id` (teeth with the same ID are joined), `site`, `sex` (unknown, female or male), `position_unit` (slice or mm), `cervix_position`, `replicate` (repeats of a slice are averaged), `d13C`, `cn_ratio`, `pct_C`, `pct_N`, `collagen_yield_pct`.

**Tooth status**

* `complete`: the last slice dates to root completion.
* `forming at death`: the last slice dates to the age at death.
* `root truncated`: root slices are plotted but not dated.
* `cusp missing`: positions are counted from the cervix, and crown slices are not dated.
* `fragment`: not supported yet.

The cervix position is needed unless positions are measured from the cervix. Samples outside the collagen quality limits (archaeological limits by default) are left out of the fit and reported.

## How it works

**Age model.** Each slice's distance from the cusp is mapped linearly onto Brown et al. (1960): crown start to crown complete between cusp and cervix, crown complete to root complete between cervix and apex. Brown's ranges are represented by their midpoints, and the uncertainty is carried as one shared age shift per draw (default SD 2 months).

**Wear.** Height lost from the cusp moves every crown slice later. Gaastra's (2016) curves give the surviving crown height from age since root formation, a logarithmic curve for M1 and M2 and a quadratic one for M3 (after Klein et al. 1983). Gaastra does not state his values of M, so they were back-calculated from his tables: 180 months for M1, 168 for M2 and 150 for M3, with a 62 mm M2 baseline. The linear option uses years since eruption at 1.5 to 2 mm per year.

**Curves and milestones.** Each method is fitted to δ15N against age. The midpoint is half of the fall and completion is 95% of the fall. A fall smaller than 2‰, or a milestone outside the sampled ages, gives no age.

**Uncertainty.** 200 draws of age at death, wear inputs and age shift, each refitted, with 5 parameter draws from each fit's covariance (1000 in all). Intervals are the middle 95% of the draws.

**Reference ages.** A reference range is treated as uniform. The probability is the share of completion draws that fall before it. With sex unknown, natural weaning pools the female and male figures.

## Sources

* Brown et al. 1960: the molar schedule. The M1 crown start of −1.25 months is worked out from its text.
* Gaastra 2016: baseline crown heights, root-formation ages and the wear curves.
* Jones and Sadler 2012b: eruption ages for the linear wear option.
* Cornevin and Lesbre 1894: the linear wear rate (page 267).
* Balasse et al. 2001: managed separation at 9 to 10 months, and the size of the δ15N fall behind the 5‰ warning.
* Reinhardt et al. 1978: natural weaning of zebu calves, females in the 9th month and males in the 11th (read as 8 to 9 and 10 to 11 months).
* DeNiro 1985, van Klinken 1999 and Guiry and Szpak 2020: collagen quality limits.

## Outputs

* **Report (HTML):** every table, both figures, warnings, settings, a methods paragraph and the sources.
* **Estimates (CSV):** one row per individual and method.
* **Project file:** data and settings, to reopen later. Results are recalculated and come out the same.
* **Figures:** δ15N against age, and completion by method, as SVG and PNG.

## Limitations

* Cattle mandibular M1 to M3 only.
* Brown et al. (1960) dated their molars from 75 slaughterhouse jaws of unknown breed and nutrition. Prehistoric cattle may have developed differently.
* With a 2 month age SD, intervals are often about ±4 months wide.
* δ15N records the end of suckling, not the start of other foods (Balasse et al. 2001).
* Dentine slices average weeks to months of growth, and collagen lags diet, so sharp changes appear blurred and slightly late.

## For developers

```bash
pip install -e ".[test]"
```

```bash
pytest
```

Browser tests in `tests/web/test_ui.py` run only when the Python Playwright package is installed.

* `src/weanage/tooth/`: the analysis engine (age model, wear, curve methods, analysis, import, exports)
* `src/weanage/web/`: the interface, the request handler (`api.py`) shared by the local server and the online version, and the online version's engine loader (`static/worker.js`)
* `.github/workflows/pages.yml`: builds and publishes the online version on every push to main
* `docs/`: the design, the build plan and the interface mock-up

Bug reports and questions are welcome as [GitHub issues](https://github.com/andymaehartley/WeanAge2.0/issues).

## Citing and licence

If you use WeanAge, please cite it with the **Cite this repository** button on this page, which reads `CITATION.cff`. Please also cite the sources of the values you rely on (listed above and in every report).

Released under the [MIT Licence](LICENSE).

### References

* Balasse M, Bocherens H, Mariotti A, Ambrose SH (2001) Detection of dietary changes by intra-tooth carbon and nitrogen isotopic analysis. *Journal of Archaeological Science* 28: 235–245.
* Brown WAB, Christofferson PV, Massler M, Weiss MB (1960) Postnatal tooth development in cattle. *American Journal of Veterinary Research* 21: 7–34.
* Gaastra JS (2016) The Quadratic Crown Height Method and bovidae. *Journal of Archaeological Science: Reports* 10: 172–190.
* Jones GG, Sadler P (2012a) A review of published sources for age at death in cattle. *Environmental Archaeology* 17: 1–10.
* Jones GG, Sadler P (2012b) Age at death in cattle: methods, older cattle and known-age reference material. *Environmental Archaeology* 17: 11–28.
* Reinhardt V, Mutiso FM, Reinhardt A (1978) Social behaviour and social relationships between female and male prepubertal bovine calves (*Bos indicus*). *Applied Animal Ethology* 4: 43–54.
