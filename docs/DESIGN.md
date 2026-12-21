# WeanAge tooth calculation: design

Date: 2026-12-06. Status: agreed design, ready for planning. Reference mock-up: `mockup.html` in this folder (also published at https://claude.ai/artifact/7EuV9CmkAeoZXes8JQWozU). The mock-up is the source of truth for look and behaviour. All numbers in it are simulated.

## Rules for whoever builds this

* Never commit or push. The owner makes every commit. Stop at the end of each task, list the changed files and suggest a commit message.
* Do not add a "Co-Authored-By" line to commits. The owner will add an attribution in code comments after checking with their professor.
* Before changing anything, read the existing WeanAge 0.3.0 code and its `DENTINE_WEANING.md` and `METHODS.md`. Where this design and the existing code conflict, ask the owner. Do not silently change existing behaviour.
* Never invent a value from the literature. Every number below is marked verified, derived or unverified. Keep those labels in code comments. The report and the interface list sources without them.
* Fail fast. If something needed for a result is missing, block the result and say why. No fallbacks or silent defaults.

## 1. Why this exists

The owner is writing an MA thesis in anthropology on one (soon two) Late Bronze Age cattle from a ritual site in Sicily where cattle were sacrificed. The question is whether the animals' mothers may have been milked (dairying), as well as or instead of the herd being raised only for sacrifice. Early weaning is the evidence for milking, because milking the mother cuts suckling short.

WeanAge should give a defensible weaning age with an honest interval for each animal, and say how likely it is that weaning ended earlier than natural weaning or a managed separation. It should also show where estimation methods disagree and how accurate each is on animals of known weaning age, since one number alone would not convince an examiner.

## 2. Goals

1. Date dentine slices from the cusp, cervix and apex of cattle M1, M2 and M3, with crown and root dated separately.
2. Correct for crown height lost to wear.
3. Fit weaning curves to δ15N and report midpoint and completion with 95% intervals.
4. Give the probability that completion came before each reference weaning age.
5. Compare five estimation methods on the same profile.
6. Measure each method's error on a known-age reference set.
7. Data entry by spreadsheet (.csv or .xlsx, drag and drop) or by hand, with a downloadable template.
8. A plain, desktop-style interface that fits one window without page scrolling, in light or dark mode, accessible to WCAG AA.

## 3. Non-goals for now

* Species other than cattle, and teeth other than M1 to M3. The code should allow more growth tables later, but none are shipped.
* Cross-tooth alignment for wear (planned later).
* Trace elements (Sr/Ca, Ba/Ca), δ13C weaning estimates, adult-female baselines, milk share, time averaging, seasonal terms, sampling planner, group statistics beyond a placeholder. Some of these exist in WeanAge 0.3.0. Keep their code if present, but hide them from this interface.

## 4. Anti-goals (failure even if it works)

* A precise-looking number that hides how approximate the age model is.
* Results produced from a value that was guessed or silently defaulted.
* An interface that looks generated: web fonts, cards, badges, coloured pills, helper text everywhere.

## 5. Constraints

* Analysis engine in Python (owner's preference). The interface must match the mock-up exactly, so it is HTML, CSS and JavaScript.
* The interface fits the window on screens wider than 820 px. Columns scroll inside, the page does not. Narrower screens scroll normally.
* Text never uses semicolons or em dashes, and uses "and" rather than "&", including in citations.

## 6. Approaches considered

1. **Python engine with the existing WeanAge browser interface restyled to the mock-up** (chosen, Claude's call). Keeps the 0.3.0 calculations, tests and command line. The interface is rebuilt from `mockup.html`.
2. **Browser-only with Python run in the browser (for example Pyodide).** One file to share, but slow to load and harder to test. Worth it only if the existing browser version already works this way. Check the repository first.
3. **Desktop toolkit (for example Qt).** Native, but cannot reproduce the mock-up exactly and adds a large dependency.

If the existing code already uses approach 2, follow it instead and tell the owner.

## 7. The interface

Three steps in the title row: 1 Data, 2 Settings, 3 Results. Later steps are disabled until the earlier ones are complete. A status bar at the bottom shows, for example, "3 teeth, 88 slices. Brown 1960. Gaastra wear. 5 methods." and, in bold, what blocks the next step. Back and Next sit at its right. A "Dark mode" checkbox sits at the top right. It starts from the device setting and remembers the choice.

Style, as in the mock-up: the system font at 13.5 px, square corners, no tinted page background, thin rules between areas, text links for small actions, tables with three horizontal rules in Results, numbered plain-text warnings.

### 7.1 Data

Left column, two tabs:

* **Import a spreadsheet.** Drop zone (also opens a file chooser with Enter), Download template, Open project, Load simulated example. Separator and decimal mark are detected automatically (comma or semicolon, point or comma). After a file loads, a "Match your columns" table maps the file's headings to template columns, remembered for files with the same headings. Required columns are listed, optional columns fold away.
* **Enter by hand.** Required fields: Specimen ID, Species (cattle only), Tooth (M1, M2, M3), Tooth status, Position measured from (cusp, cervix or apex). "More fields": Individual ID, Site, Position unit (slice number or mm), Cervix position, Slice width, Age at death. A spreadsheet grid of slices: δ15N, with "More columns" adding δ13C, C:N, %C, %N and Replicate. Enter moves down a row and adds one at the end. "Add tooth" adds or replaces the tooth.

Right column: "Teeth loaded" (with Edit and Remove links) and "Problems".

Template columns. Required: `specimen_id`, `species`, `tooth`, `tooth_status`, `position`, `position_from`, `slice_width_mm`, `age_at_death_months`, `d15N`. Optional: `individual_id`, `site`, `sex`, `position_unit`, `cervix_position`, `replicate`, `d13C`, `cn_ratio`, `pct_C`, `pct_N`, `collagen_yield_pct`. (Slice width and age at death made required while building, 2026-12-11. Slice width is needed to turn slice numbers into mm, and age at death is needed for wear.) One .xlsx template, required columns first and marked, with a sheet explaining each column.

Tooth status values and what they do:

Age at death is required for every individual. Both wear options count time in use up to death, so without it wear cannot be corrected and Results stay locked. (Added while planning, 2026-12-06.)

* `complete`: last slice dates to root completion.
* `forming at death`: last slice dates to age at death, which is then required.
* `root truncated`: root slices are plotted but not dated or fitted.
* `cusp missing`: positions count from the cervix, which is then required.
* `fragment`: needs at least one sample with a known position or age.

Inline errors: a red border and a short message ("Required", "Missing") under the field or grid cell, cleared as soon as it is fixed. The Problems list repeats them with no links. Replicates are always combined, weighted by precision.

### 7.2 Settings

Three columns.

**Age model.** Brown et al. 1960, Table 4 (mandibular molars, months), with a labelled tooth diagram:

* M1: crown starts in utero, crown complete 2 to 3, root complete 13.
* M2: crown starts 1, crown complete 12 to 13, root complete 24 to 25.
* M3: crown starts 9 to 10, crown complete 23 to 24, root complete 38.

Cusp to cervix maps linearly onto crown start to crown complete. Cervix to apex maps onto crown complete to root complete. Age uncertainty, 1 SD, default 2.0 months, added as one shared shift per draw. "Import growth table" link.

**Height lost to wear**, two options:

* *Crown height curve (Gaastra 2016)*, the default. Age = M × ((ln CH0 − ln CH) / ln CH0) + ERF. Values: M1 baseline 52 mm, roots at 6 months, M 180. M2 baseline 62 mm, roots at 18 months, M 168. M3 uses Gaastra's quadratic formula after Klein, Allwarden and Wolf 1983 (in Bailey G (ed.) *Hunter-Gatherer Economy in Prehistory*, Cambridge University Press, pp. 47–57, not seen, authors confirmed from the book's contents page, Gaastra misspells Wolf as Wold). The formula matches Klein and Cruz-Uribe 1983 *Paleobiology* 9: 70–78, Age = M × ((CH − CH0) / CH0)² + ERF, baseline 64 to 67 mm, roots at 26 months, M 150. Results stay locked until M is filled for every tooth present.
* *Linear rate since eruption (Jones and Sadler 2012b)*: years since eruption (M1 4 to 6, M2 13 to 18, M3 23 to 28 months) times 1.5 to 2 mm per year (Cornevin and Lesbre 1894, page 267).

**Weaning reference ages**, each with a citation and the milestone it is compared with:

* Balasse et al. 2001: managed separation, 9 to 10 months, compared with completion.
* Reinhardt et al. 1978: natural weaning, females in the 9th month and males in the 11th, used as 8 to 9 and 10 to 11 months.
* "Add reference" link. "Sex of individual": unknown (pool both ranges), female or male.

**Minimum fall**: a δ15N fall smaller than 2‰ gives no age, matching the owner's thesis definition of a weaning signal. Griffith and Mulville 2020 (pp. 367–381 in *The Economy of a Norse Settlement in the Outer Hebrides*, Oxbow Books) report falls of 2.1 and 2.8‰ (p. 377) but set no threshold. The report's methods paragraph also states that suckling calves sit about 3 to 3.5‰ above their mothers (Balasse et al. 2001 p. 236). The software does not use this value.

**Methods to compare**, all on. Logistic is the headline method and cannot be turned off. Piecewise linear, exponential, two-phase and elbow (WEAN-style) as in WeanAge 0.3.0.

**Known-age check**: Balasse et al. 2001 steers, on by default. "Import known-age set" link.

**Advanced**: collagen quality limits (archaeological DeNiro 1985, van Klinken 1999 and Guiry and Szpak 2020 by default, limits from the lab report, or modern mammals Guiry and Szpak 2020) and δ15N precision (0.2‰ until the lab report arrives).

### 7.3 Results

Four quarters.

* **Top left.** One summary sentence with completion, its interval, both probabilities and the range across methods. Table 1, midpoint and completion from the logistic fit. Table 2, P(completion earlier than each reference range), pooling sexes when unknown. Intervals from 1000 covariance draws.
* **Top right.** Figure 1: δ15N against age at formation. M1 circles, M2 triangles, M3 crown squares, logistic fit with 95% band, reference ranges shaded, midpoint dotted. Monochrome. "Save figure" saves PNG and SVG.
* **Bottom left.** Table 3: completion, 95% interval, error and bias on the known-age set for each method. Figure 2: completion and interval per method over the reference ranges.
* **Bottom right.** Warnings and notes as numbered lists. "Compare individuals" appears only with two or more individuals. Export: Report (HTML, with every setting, figure, table, warning, a methods paragraph and references), Estimates (CSV), Project file (data, settings and full results).

Warnings the program must raise when they apply: a δ15N drop above 5‰ (a margin above the 2.5‰ mean, 1.8 to 3.2, that Balasse et al. 2001 measured in steer M2, and above the 3 to 3.6‰ trophic and milk enrichment they cite, so the 5‰ is a judgement awaiting the professor's approval), approximate growth table, development stage that does not match age at death (for example an M3 root in an animal said to be 20 to 24 months), known-age set from one modern farm.

## 8. Sources and their status

Verified by reading the full text in this project:

* Brown WAB, Christofferson PV, Massler M, Weiss MB (1960) Postnatal tooth development in cattle. *Am. J. Vet. Res.* 21: 7–34. Molar figures come from 75 slaughterhouse jaws of unknown breed and nutrition, partly aged from incisors, and are called approximations.
* Balasse M, Bocherens H, Mariotti A, Ambrose SH (2001) *J. Archaeol. Sci.* 28: 235–245. Five steers, separation at 9 to 10 months. δ15N records the end of suckling. Warns against older animals.
* Jones GG, Sadler P (2012a) A review of published sources for age at death in cattle. *Environmental Archaeology* 17: 1–10.
* Jones GG, Sadler P (2012b) Age at death in cattle: methods, older cattle and known-age reference material. *Environmental Archaeology* 17: 11–28. Eruption ages from Table 8.
* Gaastra JS (2016) The Quadratic Crown Height Method and bovidae. *J. Archaeol. Sci. Reports* 10: 172–190.

Derived, not stated in any paper: M = 180 (M1), 168 (M2) and 150 (M3), back-calculated from Gaastra's Tables 9, 10, 13 and 14. For M3, 150 reproduces his ages at both sites. M2 baseline 62 mm matches his calculations although his Table 9 lists 61 for one site. Confirm with the owner's supervisor or the author.

Read in full but not used for values: Gifford-Gonzalez D (1991) Examining and refining the Quadratic Crown Height Method of age estimation, in Stiner MC (ed.) *Human Predators and Prey Mortality*, Westview Press, Boulder. It gives Klein's quadratic formula and finds that it underestimates the age of bison molars in their first three to four years of wear. Levine MA (1982) The use of crown height measurements and eruption-wear sequences to age horse teeth, BAR British Series 109: 223–250, horses only. Veissier I, Le Neindre P (1989) *Appl. Anim. Behav. Sci.* 24: 43–54 and Lidfors LM, Jensen P, Algers B (1994) *Ethology* 98: 321–332, both citing Reinhardt and Reinhardt 1981. Pinkerton M (2025) MSc thesis, Purdue University, literature review read.

Checked for a second age model, none usable: the Cambridge *Teeth* chapter "Teeth and age" Table 3.3 (Brown et al. 1960 grouped into half-year stages), Grant 1982 (wear stages), and Mushonga et al. 2019, Andrews 1975 and Singh et al. 2026 (incisors). Brown et al. 1960 stays the only age model.

Not used: Reinhardt and Reinhardt 1981 (not seen, cited as 8 and 11 months by Lidfors et al. 1994 and 9 and 11 by Pinkerton 2025).

## 9. Left to the builder

* How the Python engine and the interface talk to each other (follow the existing code).
* How draws, fitting and probabilities are computed (reuse WeanAge 0.3.0).
* How Balasse's Table 2 sections are converted to ages for the known-age set. Propose a method to the owner before using it, and keep the steers' data under its original citation.
* Tests: the slice-to-age mapping, wear corrections, tooth-status rules, template import with both separators and decimal marks, and the locking rules.

## 10. Open questions for the owner

* Whether the reference ages are compared with completion only, or with midpoint too.
