"""Weaning milestones for one individual, with method comparison and uncertainty."""
from collections import defaultdict

import numpy as np

from .age_model import schedule, slice_ages, to_from_cusp
from .data import Settings, Slice, ToothInput
from .models import METHODS, Fit, curve, fit, milestones
from .references import p_earlier, references
from .wear import (ERUPTION_RANGE, GAASTRA, LINEAR_RATE_RANGE, gaastra_loss, linear_loss)

# verified: archaeological C:N 2.9 to 3.6 (DeNiro 1985 as given by van Klinken 1999), yield 1% (van Klinken 1999),
# 13% C and 4.5% N minimums (Guiry and Szpak 2020 p. 1050, whose Table 2 gives >4% N).
# verified: modern mammal C:N 3.00 to 3.28, Guiry and Szpak 2020 abstract.
QC_LIMITS = {
    "archaeological": {"cn": (2.9, 3.6), "pct_C": 13.0, "pct_N": 4.5, "yield": 1.0},
    "modern": {"cn": (3.00, 3.28), "pct_C": None, "pct_N": None, "yield": None},
}
# derived: a margin above the largest expected nursing enrichment. Balasse et al. 2001 measured a mean 2.5‰ fall
# (1.8 to 3.2) in steer M2 (p. 242), and cite 3 to 3.5‰ per trophic step (p. 236) and 3.2 to 3.6‰ between cow's
# milk and diet (p. 243). The 5‰ itself comes from WeanAge DENTINE_WEANING.md. It only raises a warning.
MAX_PLAUSIBLE_DROP = 5.0  # ‰


def tooth_geometry(t: ToothInput) -> tuple[list[float], float, float]:
    """Positions in mm from the stated reference point, the cervix's distance from the cusp, and the cusp to apex length."""
    if not t.slices:
        raise ValueError(f"{t.specimen_id} has no slices")
    if t.slice_width_mm is None:
        raise ValueError(f"{t.specimen_id} needs a slice width")
    w = t.slice_width_mm
    if t.position_unit == "slice":
        if t.position_from == "cervix":
            raise ValueError(f"{t.specimen_id}: positions measured from the cervix must be given in mm")
        pos = [(s.position - 0.5) * w for s in t.slices]
        total = max(s.position for s in t.slices) * w
        cervix_ref = None if t.cervix_position is None else (t.cervix_position - 0.5) * w
    elif t.position_unit == "mm":
        pos = [s.position for s in t.slices]
        total = max(pos) + w / 2
        cervix_ref = t.cervix_position
    else:
        raise ValueError(f"{t.specimen_id}: position unit must be slice or mm")
    if t.position_from == "cervix":
        cervix = max(pos) + w / 2
        return pos, cervix, cervix - min(pos) + w / 2
    if cervix_ref is None:
        raise ValueError(f"{t.specimen_id} needs a cervix position")
    cervix = cervix_ref if t.position_from == "cusp" else total - cervix_ref
    return pos, cervix, total


def _passes_qc(s: Slice, qc: str) -> bool:
    if qc not in QC_LIMITS:
        raise ValueError("Collagen limits from the report have not been entered yet")
    lim = QC_LIMITS[qc]
    checks = [(s.cn_ratio, lambda v: lim["cn"][0] <= v <= lim["cn"][1]),
              (s.pct_C, lambda v: lim["pct_C"] is None or v >= lim["pct_C"]),
              (s.pct_N, lambda v: lim["pct_N"] is None or v >= lim["pct_N"]),
              (s.collagen_yield_pct, lambda v: lim["yield"] is None or v >= lim["yield"])]
    return all(v is None or ok(v) for v, ok in checks)


def _combine_replicates(slices: list[Slice]) -> list[Slice]:
    groups = defaultdict(list)
    for s in slices:
        groups[s.position].append(s)
    out = []
    for pos in sorted(groups):
        g = groups[pos]
        out.append(Slice(pos, float(np.mean([s.d15N for s in g])), cn_ratio=g[0].cn_ratio, pct_C=g[0].pct_C,
                         pct_N=g[0].pct_N, collagen_yield_pct=g[0].collagen_yield_pct))
    return out


def _death_age(teeth: list[ToothInput]) -> tuple[float, float]:
    ages = {t.age_at_death for t in teeth}
    if None in ages:
        raise ValueError(f"{teeth[0].individual} needs an age at death")
    if len(ages) > 1:
        raise ValueError(f"{teeth[0].individual} has teeth with different ages at death")
    return ages.pop()


def _wear(t: ToothInput, death: float, settings: Settings, rng=None) -> float:
    """Height lost (mm). With rng, the uncertain inputs are drawn from their ranges."""
    if settings.wear == "gaastra":
        base = None
        if rng is not None and t.tooth in GAASTRA:
            base = rng.uniform(64.0, 67.0) if t.tooth == "M3" else None
        return gaastra_loss(t.tooth, death, settings.m, base)
    if settings.wear == "linear":
        if rng is None:
            return linear_loss(t.tooth, death)
        return linear_loss(t.tooth, death, rng.uniform(*LINEAR_RATE_RANGE), rng.uniform(*ERUPTION_RANGE[t.tooth]))
    raise ValueError("Wear must be gaastra or linear")


def _dated(teeth, kept, death, settings, rng=None, shift=0.0):
    """Ages for every kept slice of every tooth, with wear and age-model shift applied."""
    out = []
    for t, slices in zip(teeth, kept):
        pos, cervix, total = tooth_geometry(ToothInput(**{**t.__dict__, "slices": slices}))
        ages = slice_ages(t.tooth, pos, t.position_from, cervix, total, t.status, _wear(t, death, settings, rng), death)
        out.append([None if a is None else a + shift for a in ages])
    return out


def analyse_individual(teeth: list[ToothInput], settings: Settings) -> dict:
    if not teeth:
        raise ValueError("No teeth to analyse")
    for t in teeth:
        schedule(t.tooth, t.species)
    low, high = _death_age(teeth)
    sex = teeth[0].sex or settings.sex
    rng = np.random.default_rng(settings.seed)
    notes, warnings = [], ["Brown et al. 1960 molar ages are approximations from 75 slaughterhouse jaws."]

    kept, excluded = [], 0
    for t in teeth:
        combined = _combine_replicates(t.slices)
        good = [s for s in combined if _passes_qc(s, settings.qc)]
        excluded += len(combined) - len(good)
        kept.append(good)
    if excluded:
        notes.append(f"{excluded} samples failed collagen quality limits and were left out.")

    central = _dated(teeth, kept, (low + high) / 2, settings)
    points, undated = [], 0
    for t, slices, ages in zip(teeth, kept, central):
        for s, a in zip(slices, ages):
            if a is None:
                undated += 1
            else:
                points.append({"tooth": t.tooth, "age": round(a, 3), "d15N": s.d15N})
    if undated:
        notes.append(f"{undated} slices are plotted but not dated (truncated root or missing cusp).")
    t_all = np.array([p["age"] for p in points])
    y_all = np.array([p["d15N"] for p in points])

    fits: dict[str, Fit | None] = {}
    for name in settings.methods:
        try:
            fits[name] = fit(name, t_all, y_all, settings.d15N_sd)
        except ValueError as e:
            fits[name] = None
            notes.append(f"{e}.")  # fit errors already start with the method name
    if fits.get("Logistic") is None:
        reason = next((n for n in notes if n.startswith("Logistic ")), "Reason unknown.")
        raise ValueError(f"{teeth[0].individual}: the logistic fit failed, so there is no headline result. {reason}")

    draws = {name: ([], []) for name in fits}
    band = []
    grid = np.linspace(t_all.min(), t_all.max(), 120)
    for _ in range(settings.n_age_draws):
        death = rng.uniform(low, high)
        ages = _dated(teeth, kept, death, settings, rng, rng.normal(0, settings.age_sd))
        t_d = np.array([a for tooth_ages in ages for a in tooth_ages if a is not None])
        for name, f in fits.items():
            if f is None:
                continue
            try:
                refit = fit(name, t_d, y_all, settings.d15N_sd, start=f.params)
            except ValueError:
                continue
            for p in _param_draws(refit, rng, settings.n_param_draws):
                mid, comp = milestones(refit, p)
                draws[name][0].append(mid)
                draws[name][1].append(comp)
                if name == "Logistic":
                    band.append(curve(Fit(name, p, refit.cov, refit.t_min, refit.t_max), grid))

    methods = []
    for name, f in fits.items():
        mid, comp = milestones(f, f.params) if f else (None, None)
        lo_hi = _interval(draws[name][1])
        methods.append({"name": name, "midpoint": _r(mid), "completion": _r(comp),
                        "low": _r(lo_hi[0]), "high": _r(lo_hi[1]),
                        "mid_low": _r(_interval(draws[name][0])[0]), "mid_high": _r(_interval(draws[name][0])[1])})
    headline = next(m for m in methods if m["name"] == "Logistic")
    comp_draws = [c for c in draws["Logistic"][1] if c is not None]
    refs = references(sex)
    probabilities = {r.name: round(p_earlier(comp_draws, r.low, r.high), 3) for r in refs} if headline["low"] is not None else {}
    done = [m["completion"] for m in methods if m["completion"] is not None]
    spread = [min(done), max(done)] if done else None
    if spread and len(done) > 1:
        notes.append(f"Methods differ by {spread[1] - spread[0]:.1f} months on completion.")

    lf = fits["Logistic"]
    drop = float(lf.params[1])
    if drop > MAX_PLAUSIBLE_DROP:
        warnings.append(f"δ15N drop {drop:.1f}‰ is larger than the plausible {MAX_PLAUSIBLE_DROP:.0f}‰.")
    else:
        notes.append(f"δ15N drop {drop:.1f}‰, within the plausible range.")
    m3_crown = schedule("M3").crown_complete
    for t in teeth:
        if t.tooth != "M3" or low >= m3_crown:
            continue
        pos, cervix, total = tooth_geometry(t)
        if any(to_from_cusp(x, t.position_from, cervix, total) > cervix for x in pos):
            warnings.append(f"{t.specimen_id} has root slices, but Brown et al. 1960 expect no M3 root before "
                            f"23 to 24 months. Age at death entered: {_age_text(low, high)} months.")
    if settings.wear == "gaastra":
        used = ", ".join(f"{k} {settings.m[k]:g}" for k in sorted({t.tooth for t in teeth}))
        notes.append(f"Wear uses M derived from Gaastra 2016 ({used} months).")

    band_arr = np.array(band) if band else None
    return {
        "individual": teeth[0].individual,
        "teeth": [t.tooth for t in teeth],
        "age_at_death": [low, high],
        "sex": sex,
        "headline": headline,
        "methods": methods,
        "spread": spread,
        "references": [{"name": r.name, "kind": r.kind, "low": r.low, "high": r.high} for r in refs],
        "probabilities": probabilities,
        "points": points,
        "curve": {"t": _rl(grid), "y": _rl(curve(lf, grid)),
                  "low": _rl(np.percentile(band_arr, 2.5, axis=0)) if band_arr is not None else None,
                  "high": _rl(np.percentile(band_arr, 97.5, axis=0)) if band_arr is not None else None},
        "n_draws": len(comp_draws),
        "warnings": warnings,
        "notes": notes,
    }


def _param_draws(f: Fit, rng, n: int):
    if not np.all(np.isfinite(f.cov)):
        return []
    try:
        return rng.multivariate_normal(f.params, f.cov, size=n, check_valid="raise")
    except (ValueError, np.linalg.LinAlgError):
        return []


def _interval(values) -> tuple[float | None, float | None]:
    v = [x for x in values if x is not None]
    if not values or len(v) < 0.8 * len(values):
        return None, None
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def _age_text(low: float, high: float) -> str:
    return f"{low:g}" if low == high else f"{low:g} to {high:g}"


def _r(x):
    return None if x is None else round(float(x), 2)


def _rl(a):
    return [round(float(x), 3) for x in a]
