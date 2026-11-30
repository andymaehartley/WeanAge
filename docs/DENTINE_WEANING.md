# WeanAge: weaning age from dentine collagen δ¹⁵N

This document covers only the **tooth (incremental dentine) calculation** of WeanAge 0.3.0: how
it works, what it needs, what it reports and what is still provisional. The program's other
calculations (bone collagen, enamel, kill-off profiles, diet mixing, dental age, hypoplasia, life
tables, mobility) are described in [METHODS.md](METHODS.md).

> **Status.** All five bundled tooth growth tables and several method parameters are
> placeholders (marked `TBD-LAB` in the data files and highlighted in the app). Weaning ages are
> illustrative until they are replaced; see [Placeholders](#placeholders-still-in-use).

## Contents

1. [What it does](#1-what-it-does)
2. [Input data](#2-input-data)
3. [Running it](#3-running-it)
4. [Position to age](#4-position-to-age)
5. [Collagen quality control](#5-collagen-quality-control)
6. [Curve models and weaning milestones](#6-curve-models-and-weaning-milestones)
7. [When no age is reported](#7-when-no-age-is-reported)
8. [Optional corrections](#8-optional-corrections)
9. [Breast-milk share per increment](#9-breast-milk-share-per-increment)
10. [Uncertainty](#10-uncertainty)
11. [Model comparison and averaging](#11-model-comparison-and-averaging)
12. [Warnings and diagnostics](#12-warnings-and-diagnostics)
13. [Comparing groups](#13-comparing-groups)
14. [Validation against known ages](#14-validation-against-known-ages)
15. [Planning a sampling protocol](#15-planning-a-sampling-protocol)
16. [Outputs](#16-outputs)
17. [Example datasets](#17-example-datasets)
18. [Default settings](#18-default-settings)
19. [Placeholders still in use](#placeholders-still-in-use)
20. [Limitations](#20-limitations)
21. [References](#21-references)

## 1. What it does

While a young mammal suckles, its tissues carry the higher δ¹⁵N of its mother's milk, about one
step up the food chain; after weaning, δ¹⁵N falls to the adult level (DeNiro & Epstein 1981;
Minagawa & Wada 1984; Fuller et al. 2006). Dentine grows in layers and does not remodel, so thin
slices cut along a tooth record this fall over time (Balasse et al. 2001; Beaumont et al. 2013).

For each tooth (or each animal or person, when several teeth are joined), WeanAge:

1. converts each slice's position on the tooth into an age at formation,
2. flags collagen that fails quality limits,
3. fits five candidate shapes of weaning curve,
4. reads the onset, midpoint and completion of the δ¹⁵N fall from each curve, with 95% intervals,
5. compares the models by AICc and averages them,
6. checks the result for signs that the fall is not weaning (or not reliable),
7. optionally estimates the breast-milk share at each increment,
8. compares weaning ages between sites, species, periods or any other grouping column.

It works for archaeological livestock (cattle, pig, horse growth tables are bundled) and people
(a human first-molar table is bundled).

## 2. Input data

One row per dentine slice, as CSV or Excel. Column names are matched loosely (`δ15N (‰)`, `C:N`
or `Animal` are recognised). A blank template is available in the app and at
`src/weanage/data/templates/isotope_template.csv`.

**Required**

| column | meaning |
|---|---|
| `specimen_id` | the tooth |
| `site` | site name |
| `species` | e.g. cattle, pig, horse, human (chooses the growth table) |
| `tooth` | e.g. M1, M2 (chooses the growth table) |
| `position_mm` | distance from the cusp apex to the middle of the slice, mm |
| `d15N` | collagen δ¹⁵N, ‰ AIR |

**Optional**

| column | used for |
|---|---|
| `individual_id` | teeth sharing an ID are joined into one timeline |
| `position_reference` = `cervix`, with `crown_height_mm` | positions measured from the cervix are converted |
| `increment_width_mm` | slice height, for time averaging (default 1 mm) |
| `sample_index` | slice order |
| `d13C` | δ¹³C checks, stress episodes, the δ¹³C part of the milk share |
| `d34S` | δ³⁴S shift detection |
| `pct_C`, `pct_N`, `cn_ratio`, `collagen_yield_pct` | collagen quality control |
| `period` | grouping |
| `known_weaning_age_months` | validation against known-age animals |
| `published_weaning_age_months` | agreement with published estimates |
| any other column (e.g. `sex`, burial type) | kept, and available as a grouping in Compare |

Problems (missing values, values out of range, unknown tooth) are listed row by row when the file
is loaded. IsoArcH exports can be converted with `weanage isoarch export.xlsx --site <name> -o file.csv`.

## 3. Running it

**In the app** (`weanage`, or the browser version, which runs entirely in the browser):

1. **Data.** Drop the file and tick *Tooth calculation* (or load an example). The specimen table
   lists each tooth and the age model it will use.
2. **Settings.** Choose curve models, quality limits, age models and optional corrections. Any
   setting changed from the default is marked, and *Reset to defaults* puts them back.
3. **Next: Results** (bottom right) runs the analysis. The Next button stays dark until the
   page has what the step needs.
4. **Results.** Pick a specimen: the headline weaning age with its 95% interval, the curve chart,
   the model table, the breast-milk share and the warnings.
5. **Compare.** Group comparisons, model disagreement and validation.
6. **Plan sampling.** Simulate a protocol before cutting teeth.

**From the command line**

```bash
weanage analyze teeth.csv -o estimates.csv          # one row per specimen and model
weanage validate reference.csv                      # accuracy on known-age animals
weanage run tooth teeth.csv --settings settings.json -o results.json --methods methods.md
```

## 4. Position to age

Each `position_mm` becomes an age at formation (months after birth) through the growth table for
that species and tooth: straight lines between the table's points, continued past the ends with
those samples flagged. A simple linear model can be used instead:
`age = initiation_age + position / extension_rate`.

* The cattle tables use the crown start and end ages of Brown et al. (1960): M1 is complete at
  about 2–3 months; M2 starts at about 1 month and is complete at 12–13 months. Crown heights, and
  whether growth is even along the crown, are still `TBD-LAB`.
* Each table carries an age uncertainty (1 SD, months), carried into the intervals (section 10).
* Tables can be edited in Settings, or **calibrated** from known-age reference points
  `(position, age)` with a linear, quadratic or isotonic fit; the residual SD becomes the table's
  age uncertainty.

| bundled table | age uncertainty (SD) |
|---|---|
| Cattle – mandibular M1 | 1.0 month |
| Cattle – mandibular M2 | 1.0 month |
| Pig – mandibular M1 | 0.5 month |
| Horse – M1 (cheek tooth) | 1.5 months |
| Human – permanent first molar | 6.0 months |

All five are placeholders.

## 5. Collagen quality control

A sample is flagged if its atomic C:N, %C, %N or collagen yield is outside the limits. Flagged
samples are plotted but not fitted (by default). If %C and %N are given without C:N, C:N is
computed as `(%C / %N) × (14.007 / 12.011)`.

| preset | C:N | use for |
|---|---|---|
| Archaeological (DeNiro 1985; van Klinken 1999) | 2.9–3.6, ≥ 13% C, ≥ 4.8% N, ≥ 1% yield | archaeological teeth (default) |
| Modern, mammals (Guiry & Szpak 2020) | 3.00–3.28 | modern known-age reference animals |

## 6. Curve models and weaning milestones

Every model has `post` (the adult plateau) and `drop` (the nursing enrichment, ≥ 0) and differs
only in the shape of the fall.

| model | curve | onset | midpoint | completion |
|---|---|---|---|---|
| Logistic | `post + drop / (1 + exp((t − t_mid)/s))` | `t_mid − s·ln((1−q)/q)` | `t_mid` | `t_mid + s·ln((1−q)/q)` |
| Piecewise linear | flat → straight decline over `duration` → flat | `t_start` | `t_start + duration/2` | `t_start + duration` |
| Exponential | flat, then `post + drop·exp(−(t − t_start)/τ)` | `t_start` | `t_start + τ·ln 2` | `t_start + τ·ln(1/q)` |
| Two-phase | two logistic steps: a fraction `f` of the drop at `t1`, the rest at `t1 + gap` | first step's onset | half the total drop | second step's completion |
| Elbow (WEAN-style) | 4th-degree polynomial | fitted peak | — | point farthest below the peak-to-end line |

* `q` is the transition threshold (default 0.05): onset at 5% of the drop, completion at 95%.
* **The midpoint is the reported milestone by default.** The curve is steepest there, so it is dated
  most precisely. Completion depends on how slowly δ¹⁵N levels off and is often much later than the
  end of suckling. Onset and completion are reported alongside.
* Two-phase describes staged weaning (supplementary feeding, then final weaning) and reports the
  intermediate δ¹⁵N level and how long that stage lasted. AICc decides whether the extra step is
  supported.
* Elbow re-implements WEAN (Ganiatsou et al. 2023). By default both axes are rescaled to 0–1
  before measuring distance, so the result does not depend on units.
* Fitting uses bounded nonlinear least squares from 10–20 starting points, keeping the best fit.
  A known analytical SD is used as each point's measurement error.

## 7. When no age is reported

A curve can be fitted to any series, including a flat, noisy one. So:

* A model reports **no weaning age** when its fitted fall is below the minimum (default 1‰) or the
  fall is centred before birth. The elbow model also reports none when δ¹⁵N never falls after its
  peak or its interval spans more than 80% of the sampled ages. The fitted curve is still drawn.
* An age **later than the last sample** (or earlier than the first) is reported only as a bound,
  "after X months" (or "before X months"), with no interval, and is left out of group comparisons.
* The **model average** is given only when the models that report an age hold at least half of the
  total support.

## 8. Optional corrections

* **Time averaging** (after Tsutaya 2020 and MDSS). A slice is a disc of dentine with a height
  (the slice width) and a depth from the enamel to the pulp. Growth layers run at an angle, so
  dentine at relative depth `d` formed when the growth front was `growth_layer_offset_mm × d`
  further along the tooth. Each slice is covered by an 8 × 8 grid over height and depth, each point
  converted to an age, with inner dentine weighted less (down to `inner_dentine_weight` at the pulp).
  The sample is fitted as the weighted average of the curve over the grid, so the curve describes
  the underlying diet change, not the blurred one. `growth_layer_offset_mm` = dentine thickness ÷
  tan(angle of the growth layers to the tooth axis), both measurable on a thin section.
* **Seasonal term.** `a·sin(2πt/P) + b·cos(2πt/P)` (default `P` = 12 months) is added to every
  parametric curve, so a yearly pasture or fodder cycle is not mistaken for weaning.
* **Adult-female baseline** (after WARN, Tsutaya & Yoneda 2013). Enter the mean and SD of adult-female
  δ¹⁵N (and δ¹³C) for each site and species. Results then report the nursing enrichment above the
  female mean, and the adult plateau can optionally be held within ±2 SD of it.

## 9. Breast-milk share per increment

With an adult-female baseline, each increment is treated as a mix of collagen made on breast milk
alone and on the adult diet alone (the WARN idea applied increment by increment). For a milk share
`p` (and an optional third weaning food `o`):

```
expected  = (p + adult)·baseline + p·E + o·food
variance  = (p + adult)²·sd_baseline² + p²·sd_E² + o²·sd_food² + sd_measurement²
```

for δ¹⁵N, and for δ¹³C when the baseline has it. `E` (δ¹⁵N) is the species' nursing-enrichment prior
(humans: 1.9 ± 0.9‰, WARN); the δ¹³C enrichment is 1.0 ± 0.5‰ (Fuller et al. 2006). The posterior
is computed exactly on a grid with a flat prior. Reported per increment: the posterior mean milk
share and its 95% interval, and the first age after which the mean stays below one half. A third
food needs δ¹³C for both the food and the baseline. Dentine increments average weeks to months and
collagen lags the diet (Beaumont et al. 2015; Tsutaya 2020), so the curve is smoothed and slightly late.

## 10. Uncertainty

* **Covariance** (default): 1000 random parameter sets are drawn from each fit's covariance and the
  milestones recomputed for each.
* **Bootstrap**: the curve is refitted 200 times to the fitted values plus reshuffled residuals.
* The growth table's age uncertainty is added as **one shared shift per draw**, because an error in
  the age model moves every slice of a tooth together.

The 95% interval is the middle 95% of the draws.

## 11. Model comparison and averaging

Each model's AICc (Hurvich & Tsai 1989) gives ΔAICc and Akaike weights (Burnham & Anderson 2002).
The best model has the lowest AICc. The model average weights the estimates of the models that report
an age by their Akaike weights, rescaled to sum to 1; its interval mixes those models' draws in the
same proportions. Compare lists, for each specimen, the range of estimates across models.

## 12. Warnings and diagnostics

| check | rule |
|---|---|
| No clear weaning signal | drop below the minimum (1‰) |
| Implausibly large drop | above 5‰ (suckling raises δ¹⁵N by about 3–4‰; measured nursing enrichment is usually 2–3‰: Balasse et al. 2001; Fuller et al. 2006); the same limit applies to nursing δ¹⁵N above the adult-female baseline |
| Milestone beyond the samples | reported as a bound (section 7) |
| Rising profile | δ¹⁵N increases with age (Spearman ρ > 0.3, p < 0.05); stress and starvation can raise δ¹⁵N (Beaumont & Montgomery 2016) |
| δ¹³C across weaning | mean δ¹³C after weaning minus before; in known-age calves δ¹³C rose as δ¹⁵N fell (Balasse et al. 2001), so for cattle a fall of ≥ 0.5‰ is flagged |
| Seasonality | F-test for a yearly cycle in the residuals and in detrended δ¹³C (p < 0.05 and ≥ 0.2‰ / 0.3‰; needs ¾ of a year of data) |
| Stress episodes | runs of ≥ 2 slices with δ¹⁵N ≥ 0.5‰ above the fitted curve while δ¹³C is ≥ 0.3‰ below its expected level (needs ≥ 6 δ¹³C values) |
| δ³⁴S shifts | one to three flat stretches chosen by BIC; shifts ≥ 2‰ reported; δ³⁴S follows bedrock and sea spray, so a shift suggests a move or diet change (Nehlich 2015) |

## 13. Comparing groups

Estimates (each specimen's best model, the model average, or one chosen model) are grouped by site,
species, period or any other column of the table.

* Summary: n, mean, SD, median, range and a 95% confidence interval.
* **Random-effects means** (DerSimonian & Laird 1986), allowing real between-animal variation on top of
  each estimate's own uncertainty; a Q-test and pairwise tests with Holm (1979) correction.
* **Permutation test**: 5000 shuffles of the group labels.
* **Two-stage hierarchical Bayesian model**: `estimate_i ~ N(θ_i, SE_i)`, `θ_i ~ N(μ_group, τ)`,
  `τ ~ half-Cauchy(3)` (Gelman 2006), fitted by Gibbs sampling (4 chains × 2000 draws) with split-R̂
  (Vehtari et al. 2021). It gives the probability that one group weaned earlier than another.
* **One-stage model**: the logistic curves of every specimen and the group comparison are estimated
  together from the raw δ¹⁵N values, so uncertainty in each curve's shape and each tooth's age model
  reaches the comparison directly. Logistic curve only; teeth whose own milestone lies outside their
  samples are left out and listed.

## 14. Validation against known ages

When `known_weaning_age_months` is present, each model's bias, mean absolute error, RMSE, Pearson r and
95% interval coverage are reported (*Compare → Validation*, or `weanage validate`). With
`published_weaning_age_months`, the same metrics measure agreement with published estimates. See
[VALIDATION.md](VALIDATION.md).

## 15. Planning a sampling protocol

The planner invents teeth with known weaning curves (midpoint, steepness and drop drawn from your
ranges; logistic, piecewise, exponential, two-phase or a mix) and "cuts" them as the lab would: slice
spacing and height, growth-layer offset, measurement noise, missing samples and age-model error. It
runs the full analysis and scores each model against the truth (MAE, bias, RMSE, coverage, share
dated). Sweeping one setting (e.g. 0.5, 1 and 2 mm slices) with the same random seed shows which
protocol is accurate enough. The data are simulated with the models being fitted, so it tests the
design, not the models.

## 16. Outputs

* **Estimates (CSV)**: one row per specimen and model, with onset, midpoint and completion, their
  95% intervals, `<milestone>_beyond` bounds, the Akaike weight and which model is best.
* **Full results (JSON)**: everything shown in the app, including each fit's drop, RMSE and ΔAICc.
* **Figures**: every chart as SVG or PNG, redrawn in light colours on white with a caption.
* **Report (HTML)**: every setting, chart, table, warning and reference; print it to PDF.
* **Methods text**: a paragraph written from the settings used, with references, the placeholders still
  in use, and any setting changed from the defaults.
* **Project file**: data, settings and results, to reopen later.

## 17. Example datasets

| example | what | assumptions |
|---|---|---|
| Khami and Bornais cattle (IsoArcH, CC BY 4.0) | 11 archaeological cattle: Khami, Zimbabwe, AD 1475–1650 (Dyvart, Sealy & Fredriksen 2018); Bornais, Outer Hebrides, AD 1000–1400 (Griffith & Mulville 2020) | IsoArcH gives slice order, not position: zone 1 is assumed to be at the cervix, and slices are spread evenly over the crown |
| Mikulčice human first molars (CIMA, CC BY-SA) | 12 first molars, 10 dentine sections each, 9th–10th c. AD (Kaupová et al. 2024) | the ten sections are assumed equal in height and to span the whole first molar, section 1 at the crown |

Both sets of assumptions should be checked against the original publications before use; see
`src/weanage/data/examples/README.md`. A simulated dataset with known answers is used by the tests
(`tests/data/synthetic_example.csv`).

## 18. Default settings

| setting | default |
|---|---|
| models | logistic, piecewise linear, exponential, two-phase, elbow |
| reported milestone | midpoint |
| transition threshold `q` | 0.05 (onset 5%, completion 95% of the drop) |
| minimum weaning drop | 1.0‰ |
| largest plausible drop | 5.0‰ |
| uncertainty | covariance, 1000 draws (bootstrap: 200 refits) |
| collagen QC | C:N 2.9–3.6, ≥ 13.0% C, ≥ 4.8% N, ≥ 1.0% yield; failed samples not fitted |
| time averaging | off (slice width 1 mm, growth-layer offset 0 mm, inner dentine weight 1) |
| seasonal term | off (period 12 months) |
| stress episode limits | δ¹⁵N 0.5‰, δ¹³C 0.3‰ |
| δ³⁴S minimum shift | 2.0‰ |
| δ¹³C nursing enrichment (milk share) | 1.0 ± 0.5‰ |
| elbow axes rescaled to 0–1 | on |
| random seed | 42 |

## Placeholders still in use

Values marked `TBD-LAB` that affect the tooth calculation (the full list is in
[LAB_DATA_TBD.md](LAB_DATA_TBD.md) and the checklist in [LAB_CHECKLIST.md](LAB_CHECKLIST.md)):

* all five growth tables (crown heights, formation ages along the tooth, and their age uncertainty);
* the collagen quality-control limits used by the laboratory;
* `analytical_sd_permil` (the lab's δ¹⁵N precision);
* `min_weaning_drop_permil` and `transition_threshold`, to be set from a known-age reference set;
* `growth_layer_offset_mm` and `inner_dentine_weight` (slice geometry, for time averaging);
* `adult_baselines` (adult-female δ¹⁵N and δ¹³C per site and species);
* `reference_dataset` (known-age animals for validation).

## 20. Limitations

* Growth layers are treated as straight and the tooth as round in cross-section.
* Ages are only as good as the growth table; until the tables are measured, results are illustrative.
* Increments average weeks to months of growth and collagen lags the diet, so sharp diet changes are
  blurred and slightly late, even with time averaging.
* The one-stage model uses the logistic curve only.
* Animals that died young are not a random sample of the herd (for example culled surplus calves in
  dairying), just as children who died are not a random sample of the living.

## 21. References

* Balasse M, Bocherens H, Mariotti A, Ambrose SH (2001) *J. Archaeol. Sci.* 28: 235–245.
* Balasse M, Tresset A (2002) *J. Archaeol. Sci.* 29: 853–859.
* Balasse M et al. (2021) *Sci. Rep.* 11: 8185.
* Beaumont J, Gledhill A, Lee-Thorp J, Montgomery J (2013) *Archaeometry* 55: 277–295.
* Beaumont J, Montgomery J (2016) *PLoS ONE* 11: e0160065.
* Beaumont J, Montgomery J, Buckberry J, Jay M (2015) *Am. J. Phys. Anthropol.* 157: 441–457.
* Brown WAB, Christofferson PV, Massler M, Weiss MB (1960) *Am. J. Vet. Res.* 21: 7–34.
* Burnham KP, Anderson DR (2002) *Model Selection and Multimodel Inference*, 2nd ed. Springer.
* Cocozza C, Cirelli E, Groß M, Teegen W-R, Fernandes R (2022) *Sci. Data* 9: 354 (CIMA).
* DeNiro MJ (1985) *Nature* 317: 806–809.
* DeNiro MJ, Epstein S (1981) *Geochim. Cosmochim. Acta* 45: 341–351.
* DerSimonian R, Laird N (1986) *Control. Clin. Trials* 7: 177–188.
* Dyvart M, Sealy J, Fredriksen PD (2018) *Azania* 53: 507–527.
* Fuller BT, Fuller JL, Harris DA, Hedges REM (2006) *Am. J. Phys. Anthropol.* 129: 279–293.
* Ganiatsou E, Souleles A, Papageorgopoulou C (2023) *Archaeol. Anthropol. Sci.* 15: 50 (WEAN).
* Gelman A (2006) *Bayesian Anal.* 1: 515–534.
* Griffith R, Mulville J (2020) In Sharples N (ed.) *The Economy of a Norse Settlement in the Outer Hebrides*, Oxbow, 367–381.
* Guiry EJ, Szpak P (2020) *Methods Ecol. Evol.* 11: 1049–1060.
* Holm S (1979) *Scand. J. Stat.* 6: 65–70.
* Hurvich CM, Tsai C-L (1989) *Biometrika* 76: 297–307.
* Kaupová S et al. (2024) *Archaeol. Anthropol. Sci.* 16: 16.
* Minagawa M, Wada E (1984) *Geochim. Cosmochim. Acta* 48: 1135–1140.
* Nehlich O (2015) *Earth-Sci. Rev.* 142: 1–17.
* Tsutaya T (2020) *Am. J. Phys. Anthropol.* 173: 748–759 (MDSS).
* Tsutaya T, Yoneda M (2013) *PLoS ONE* 8: e72327 (WARN).
* van Klinken GJ (1999) *J. Archaeol. Sci.* 26: 687–695.
* Vehtari A, Gelman A, Simpson D, Carpenter B, Bürkner P-C (2021) *Bayesian Anal.* 16: 667–718.
