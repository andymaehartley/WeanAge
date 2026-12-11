"""Slice position to age at formation, from the Brown et al. 1960 molar schedule.

Positions are in mm. Internally every position is converted to its distance from
the surviving cusp. "From cervix" positions are signed: positive toward the cusp,
negative toward the apex.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ToothSchedule:
    crown_start: float
    crown_complete: float
    root_complete: float


# Ages in months. Brown's ranges are represented by their midpoints. The age SD
# set in Settings carries the uncertainty.
BROWN_1960 = {
    # derived: Brown et al. 1960 text, one third of the M1 crown is formed at birth
    # and the crown is complete at 2.5 months, so the crown starts at -1.25 months.
    # verified: crown complete 2 to 3 and root complete 13, Brown et al. 1960 Table 4.
    "M1": ToothSchedule(-1.25, 2.5, 13.0),
    # verified: Brown et al. 1960 Table 4 (1, 12 to 13, 24 to 25)
    "M2": ToothSchedule(1.0, 12.5, 24.5),
    # verified: Brown et al. 1960 Table 4 (9 to 10, 23 to 24, 38)
    "M3": ToothSchedule(9.5, 23.5, 38.0),
}

STATUSES = ("complete", "forming at death", "root truncated", "cusp missing", "fragment")
REFERENCE_POINTS = ("cusp", "cervix", "apex")


def schedule(tooth: str, species: str = "cattle") -> ToothSchedule:
    if species != "cattle" or tooth not in BROWN_1960:
        raise ValueError(f"No growth table for {species} {tooth}")
    return BROWN_1960[tooth]


def to_from_cusp(position: float, position_from: str, cervix_mm: float, total_mm: float) -> float:
    if position_from == "cusp":
        return position
    if position_from == "cervix":
        return cervix_mm - position
    if position_from == "apex":
        return total_mm - position
    raise ValueError(f"Position must be measured from the cusp, cervix or apex, not '{position_from}'")


def slice_ages(tooth: str, positions_mm: list[float], position_from: str, cervix_mm: float | None,
               total_mm: float, status: str, wear_mm: float, age_at_death: float | None) -> list[float | None]:
    """Age at formation (months) for each position. None marks a slice that cannot be dated."""
    s = schedule(tooth)
    if status not in STATUSES:
        raise ValueError(f"Unknown tooth status '{status}'")
    if status == "fragment":
        raise ValueError("A fragment needs at least one sample with a known position or age")
    if cervix_mm is None:
        raise ValueError(f"{tooth} needs a cervix position")
    if status == "forming at death" and age_at_death is None:
        raise ValueError(f"{tooth} is still forming, so it needs an age at death")
    root_end = age_at_death if status == "forming at death" else s.root_complete
    ages = []
    for x in positions_mm:
        p = to_from_cusp(x, position_from, cervix_mm, total_mm)
        if p <= cervix_mm:
            if status == "cusp missing":
                ages.append(None)
            else:
                ages.append(s.crown_start + (p + wear_mm) / (cervix_mm + wear_mm) * (s.crown_complete - s.crown_start))
        elif status == "root truncated":
            ages.append(None)
        else:
            ages.append(s.crown_complete + (p - cervix_mm) / (total_mm - cervix_mm) * (root_end - s.crown_complete))
    return ages
