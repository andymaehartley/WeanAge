"""Error of each method on animals whose weaning age is known.

Known-age animals are given with ages already assigned to each sample, so no growth
table is involved. The Balasse et al. 2001 steers are not shipped yet: converting
their 4 mm sections to ages needs the owner's approval of a method.
"""
import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .data import Settings
from .models import fit, milestones


@dataclass
class KnownAgeAnimal:
    spec: str
    known_low: float
    known_high: float
    samples: list[tuple[float, float]]  # (age in months, δ15N)


def check_methods(animals: list[KnownAgeAnimal], settings: Settings) -> dict[str, tuple[float | None, float | None]]:
    """Method name to (mean absolute error, mean bias) of completion against the middle of the known range."""
    if not animals:
        raise ValueError("No known-age animals loaded")
    out = {}
    for name in settings.methods:
        diffs = []
        for a in animals:
            t, y = np.array(a.samples, float).T
            f = fit(name, t, y, settings.d15N_sd)
            _, comp = milestones(f, f.params)
            if comp is not None:
                diffs.append(comp - (a.known_low + a.known_high) / 2)
        out[name] = (float(np.mean(np.abs(diffs))), float(np.mean(diffs))) if diffs else (None, None)
    return out


def read_known_age_csv(path: Path) -> list[KnownAgeAnimal]:
    need = ["specimen_id", "known_weaning_low", "known_weaning_high", "age_months", "d15N"]
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    missing = [c for c in need if rows and c not in rows[0]]
    if not rows or missing:
        raise ValueError(f"Known-age file needs the columns {', '.join(need)}")
    groups = defaultdict(list)
    for i, r in enumerate(rows, start=2):
        try:
            groups[(r["specimen_id"], float(r["known_weaning_low"]), float(r["known_weaning_high"]))].append(
                (float(r["age_months"]), float(r["d15N"])))
        except ValueError:
            raise ValueError(f"Known-age file row {i} has a value that is not a number")
    return [KnownAgeAnimal(s, lo, hi, samples) for (s, lo, hi), samples in groups.items()]
