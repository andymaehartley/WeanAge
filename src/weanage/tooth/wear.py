"""Crown height lost to wear by the time of death, in mm."""
import math

# Baseline crown height at root formation (mm) and age at root formation (months).
GAASTRA = {
    # verified: Gaastra 2016 Tables 1 and 13 (M1 52 mm, roots at 6 months)
    "M1": (52.0, 6.0),
    # verified: roots at 18 months, Gaastra 2016 Table 1. derived: 62 mm reproduces
    # his Table 14 ages at both sites, although his Table 9 lists 61 for one site.
    "M2": (62.0, 18.0),
    # verified: 64 to 67 mm (midpoint used), roots at 26 months, Gaastra 2016 Tables 1, 9, 13
    "M3": (65.5, 26.0),
}

# derived: back-calculated from Gaastra 2016 Tables 9, 10, 13 and 14. Not stated in the paper.
# M3 uses his quadratic formula after Klein et al. 1983, and 150 reproduces his M3 ages at both sites.
# verified: the same formula, with M = AGEpel - AGEe, in Klein and Cruz-Uribe 1983 Paleobiology 9: 70-78.
DEFAULT_M = {"M1": 180.0, "M2": 168.0, "M3": 150.0}

# verified: Jones and Sadler 2012b Table 8, midpoints of the half-up to first-wear stages
# (M1 4 to 6, M2 13 to 18, M3 23 to 28 months)
ERUPTION = {"M1": 5.0, "M2": 15.5, "M3": 25.5}
ERUPTION_RANGE = {"M1": (4.0, 6.0), "M2": (13.0, 18.0), "M3": (23.0, 28.0)}

# verified: Cornevin and Lesbre 1894 p. 267, 1.5 to 2 mm per year once the tooth rows are complete
LINEAR_RATE = 1.75
LINEAR_RATE_RANGE = (1.5, 2.0)


def _need_age(tooth: str, age_at_death: float | None) -> float:
    if age_at_death is None:
        raise ValueError(f"Wear on {tooth} needs the individual's age at death")
    return age_at_death


def gaastra_loss(tooth: str, age_at_death: float | None, m: dict[str, float],
                 baseline: float | None = None) -> float:
    """Gaastra 2016, solved for the height lost. M1 and M2: age = M * (ln CH0 - ln CH) / ln CH0 + ERF.
    M3: age = M * ((CH - CH0) / CH0)^2 + ERF."""
    age = _need_age(tooth, age_at_death)
    if tooth not in GAASTRA:
        raise ValueError(f"No wear curve for {tooth}")
    if m.get(tooth) is None:
        raise ValueError(f"Fill in M for {tooth}")
    ch0, erf = GAASTRA[tooth]
    ch0 = baseline if baseline is not None else ch0
    if age <= erf:
        return 0.0
    if tooth == "M3":
        return ch0 * math.sqrt((age - erf) / m[tooth])
    surviving = math.exp(math.log(ch0) * (1 - (age - erf) / m[tooth]))
    return ch0 - surviving


def linear_loss(tooth: str, age_at_death: float | None, rate_mm_per_year: float = LINEAR_RATE,
                eruption: float | None = None) -> float:
    age = _need_age(tooth, age_at_death)
    if tooth not in ERUPTION:
        raise ValueError(f"No eruption age for {tooth}")
    start = ERUPTION[tooth] if eruption is None else eruption
    return rate_mm_per_year * max(0.0, age - start) / 12
