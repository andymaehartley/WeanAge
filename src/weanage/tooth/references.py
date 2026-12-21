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


def natural_range(sex: str) -> tuple[float, float]:
    # verified: Reinhardt et al. 1978 p. 44, Boran zebu calves weaned on average "in the 9th" month (females)
    # and "in the 11th" month (males). derived: the 9th month is read as 8 to 9 months of age, the 11th as 10 to 11.
    ranges = {"unknown": (8.0, 11.0), "female": (8.0, 9.0), "male": (10.0, 11.0)}
    if sex not in ranges:
        raise ValueError(f"Sex must be unknown, female or male, not '{sex}'")
    return ranges[sex]


def references(sex: str) -> list[Reference]:
    low, high = natural_range(sex)
    return [
        # verified: Balasse et al. 2001, calves separated from their mothers at 9 to 10 months
        Reference("Balasse et al. 2001", "Managed separation", 9.0, 10.0, "completion"),
        Reference("Reinhardt et al. 1978", "Natural", low, high, "completion"),
    ]


def p_earlier(draws: Sequence[float], low: float, high: float) -> float:
    """Mean probability that a draw lies before a reference age spread uniformly over [low, high]."""
    c = np.asarray(draws, dtype=float)
    if c.size == 0:
        raise ValueError("No draws to compare with the reference")
    if low == high:
        return float(np.mean(c < low))
    return float(np.mean(np.clip((high - c) / (high - low), 0, 1)))
