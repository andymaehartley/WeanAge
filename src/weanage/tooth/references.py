"""Reference weaning ages and the probability that weaning ended earlier."""
from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class Reference:
    name: str
    kind: str
    low: float
    high: float
    milestone: str
    status: str


def natural_range(sex: str) -> tuple[float, float]:
    # unverified: Reinhardt and Reinhardt 1981, natural weaning of zebu calves,
    # females 8.8 and males 11.3 months (seen in search snippets only)
    ranges = {"unknown": (8.8, 11.3), "female": (8.8, 8.8), "male": (11.3, 11.3)}
    if sex not in ranges:
        raise ValueError(f"Sex must be unknown, female or male, not '{sex}'")
    return ranges[sex]


def references(sex: str) -> list[Reference]:
    low, high = natural_range(sex)
    return [
        # verified: Balasse et al. 2001, calves separated from their mothers at 9 to 10 months
        Reference("Balasse et al. 2001", "Managed separation", 9.0, 10.0, "completion", "verified"),
        Reference("Reinhardt and Reinhardt 1981", "Natural", low, high, "completion", "unverified"),
    ]


def p_earlier(draws: Sequence[float], low: float, high: float) -> float:
    """Mean probability that a draw lies before a reference age spread uniformly over [low, high]."""
    c = np.asarray(draws, dtype=float)
    if c.size == 0:
        raise ValueError("No draws to compare with the reference")
    if low == high:
        return float(np.mean(c < low))
    return float(np.mean(np.clip((high - c) / (high - low), 0, 1)))
