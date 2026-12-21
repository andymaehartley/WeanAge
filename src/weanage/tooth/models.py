"""The five weaning curve methods, as described in WeanAge's DENTINE_WEANING.md.

Each method fits δ15N against age and reads two milestones from the fitted curve:
the midpoint (half the fall) and completion (95% of the fall). A fall smaller than
MIN_DROP, or a milestone outside the sampled ages, reports no age.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.optimize import brentq, curve_fit

METHODS = ("Logistic", "Piecewise linear", "Exponential", "Two-phase", "Elbow (WEAN-style)")
Q = 0.05          # completion at 95% of the fall
# derived: the owner's thesis threshold. Griffith and Mulville 2020 p. 377 report weaning falls of 2.1 and 2.8‰
# in Norse cattle M1 and read a 1.0‰ decline as no weaning signature. They set no threshold themselves.
# Balasse et al. 2001 p. 242 measured falls of 1.8 to 3.2‰ in steer M2, so a real fall can be smaller.
MIN_DROP = 2.0    # ‰, smaller falls are not treated as weaning
MIN_POINTS = 7


@dataclass
class Fit:
    method: str
    params: np.ndarray
    cov: np.ndarray
    t_min: float
    t_max: float


def _logistic(t, post, drop, mid, s):
    return post + drop / (1 + np.exp(np.clip((t - mid) / s, -60, 60)))


def _piecewise(t, post, drop, start, dur):
    return post + drop * (1 - np.clip((t - start) / dur, 0, 1))


def _exponential(t, post, drop, start, tau):
    return post + drop * np.exp(-np.clip(t - start, 0, None) / tau)


def _two_phase(t, post, drop, t1, gap, s, f):
    step = lambda c: 1 / (1 + np.exp(np.clip((t - c) / s, -60, 60)))
    return post + drop * (f * step(t1) + (1 - f) * step(t1 + gap))


CURVES: dict[str, Callable] = {"Logistic": _logistic, "Piecewise linear": _piecewise,
                               "Exponential": _exponential, "Two-phase": _two_phase}


def _starts(method, t, y):
    lo, hi, span = t.min(), t.max(), t.max() - t.min()
    post, drop = float(np.percentile(y, 10)), float(np.ptp(y))
    centres = np.quantile(t, [0.2, 0.35, 0.5, 0.65, 0.8])
    ylo, yhi = y.min() - 5, y.max() + 5
    if method == "Logistic":
        return [[post, drop, c, span / 20] for c in centres], ([ylo, 0, lo, 0.05], [yhi, 15, hi, span])
    if method == "Piecewise linear":
        return [[post, drop, c, span / 10] for c in centres], ([ylo, 0, lo, 0.05], [yhi, 15, hi, span])
    if method == "Exponential":
        return [[post, drop, c, span / 20] for c in centres], ([ylo, 0, lo, 0.05], [yhi, 15, hi, span])
    return ([[post, drop, c, span / 20, span / 20, 0.5] for c in centres],
            ([ylo, 0, lo, 0, 0.05, 0.05], [yhi, 15, hi, span, span, 0.95]))


def fit(method: str, t, y, sd: float, start=None) -> Fit:
    """Least-squares fit. With start, only that starting point is tried (used for refits in the draws)."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    if len(t) < MIN_POINTS:
        raise ValueError(f"{method} needs at least {MIN_POINTS} dated samples, got {len(t)}")
    if method == "Elbow (WEAN-style)":
        coef, cov = np.polyfit(t, y, 4, w=np.full_like(t, 1 / sd), cov="unscaled")
        return Fit(method, coef, cov, t.min(), t.max())
    if method not in CURVES:
        raise ValueError(f"Unknown method '{method}'")
    starts, bounds = _starts(method, t, y)
    if start is not None:
        starts = [np.clip(start, np.array(bounds[0]) + 1e-9, np.array(bounds[1]) - 1e-9)]
    best = None
    for p0 in starts:
        try:
            p, cov = curve_fit(CURVES[method], t, y, p0=p0, bounds=bounds, sigma=np.full_like(t, sd),
                               absolute_sigma=True, maxfev=20000)
        except RuntimeError:
            continue
        sse = float(np.sum((CURVES[method](t, *p) - y) ** 2))
        if best is None or sse < best[0]:
            best = (sse, p, cov)
    if best is None:
        raise ValueError(f"{method} could not be fitted")
    return Fit(method, best[1], best[2], t.min(), t.max())


def _inside(f: Fit, x: float | None) -> float | None:
    return x if x is not None and f.t_min <= x <= f.t_max else None


def milestones(f: Fit, p) -> tuple[float | None, float | None]:
    """(midpoint, completion) in months for parameter set p. None where there is no age."""
    k = np.log((1 - Q) / Q)
    if f.method == "Elbow (WEAN-style)":
        return None, _inside(f, _elbow(f, p))
    post, drop = p[0], p[1]
    if drop < MIN_DROP or not _valid(f.method, p):
        return None, None
    if f.method == "Logistic":
        mid, comp = p[2], p[2] + p[3] * k
    elif f.method == "Piecewise linear":
        mid, comp = p[2] + p[3] / 2, p[2] + p[3]
    elif f.method == "Exponential":
        mid, comp = p[2] + p[3] * np.log(2), p[2] + p[3] * np.log(1 / Q)
    else:
        t1, gap, s = p[2], p[3], p[4]
        g = lambda x: _two_phase(x, *p) - (post + drop / 2)
        mid = brentq(g, t1 - 60 * s, t1 + gap + 60 * s)  # g falls from +drop/2 to -drop/2 across this bracket
        comp = t1 + gap + s * k
    return _inside(f, float(mid)), _inside(f, float(comp))


def _valid(method: str, p) -> bool:
    """A drawn parameter set must still describe a falling curve."""
    if method == "Two-phase":
        return p[3] >= 0 and p[4] > 0 and 0 < p[5] < 1
    return p[3] > 0


def _elbow(f: Fit, coef) -> float | None:
    """WEAN-style elbow: the point farthest below the line from the peak to the end, both axes scaled 0 to 1."""
    grid = np.linspace(f.t_min, f.t_max, 400)
    y = np.polyval(coef, grid)
    i = int(np.argmax(y))
    if y[i] - y[-1] < MIN_DROP or i >= len(grid) - 2:
        return None
    gx = (grid[i:] - grid[0]) / (grid[-1] - grid[0])
    gy = (y[i:] - y.min()) / (y.max() - y.min())
    chord = gy[0] + (gy[-1] - gy[0]) * (gx - gx[0]) / (gx[-1] - gx[0])
    below = chord - gy
    j = int(np.argmax(below))
    return float(grid[i + j]) if below[j] > 0 else None


def curve(f: Fit, t):
    """Fitted δ15N values at ages t, for plotting."""
    t = np.asarray(t, float)
    if f.method == "Elbow (WEAN-style)":
        return np.polyval(f.params, t)
    return CURVES[f.method](t, *f.params)
