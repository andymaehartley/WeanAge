"""A simulated individual for trying the program. Not real data."""
import numpy as np

from .data import Slice, ToothInput

# Simulated logistic weaning curve: midpoint 9.3 months, scale 0.6, adult plateau 5.6‰, fall 2.6‰.
MID, SCALE, POST, DROP = 9.3, 0.6, 5.6, 2.6


def _d15n(age, rng):
    return POST + DROP / (1 + np.exp((age - MID) / SCALE)) + rng.normal(0, 0.15)


def simulated_example(age_at_death=(36.0, 40.0)) -> list[ToothInput]:
    """SIC01 with M1, M2 and a root-truncated M3, sliced at 1 mm from the cusp. Ages follow Brown 1960 without wear."""
    rng = np.random.default_rng(7)
    # (tooth, slices, cervix slice, status, crown start, crown complete, root end)
    spec = [("M1", 26, 9, "complete", -1.25, 2.5, 13.0), ("M2", 38, 16, "complete", 1.0, 12.5, 24.5),
            ("M3", 24, 18, "root truncated", 9.5, 23.5, 38.0)]
    teeth = []
    for tooth, n, cervix, status, a0, a1, a2 in spec:
        c, total = cervix - 0.5, float(n)
        slices = []
        for i in range(1, n + 1):
            p = i - 0.5
            age = a0 + p / c * (a1 - a0) if p <= c else a1 + (p - c) / (total - c) * (a2 - a1)
            slices.append(Slice(float(i), round(float(_d15n(age, rng)), 2), cn_ratio=3.2))
        teeth.append(ToothInput(f"SIC01-{tooth}", "cattle", tooth, status, "cusp", slices, individual_id="SIC01",
                                site="Simulated", slice_width_mm=1.0, cervix_position=float(cervix),
                                age_at_death=age_at_death))
    return teeth
