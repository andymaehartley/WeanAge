"""Input records shared by import, hand entry and analysis."""
from dataclasses import dataclass, field

from .models import METHODS


@dataclass
class Slice:
    position: float
    d15N: float
    d13C: float | None = None
    cn_ratio: float | None = None
    pct_C: float | None = None
    pct_N: float | None = None
    collagen_yield_pct: float | None = None
    replicate: str | None = None


@dataclass
class ToothInput:
    specimen_id: str
    species: str
    tooth: str
    status: str
    position_from: str
    slices: list[Slice]
    individual_id: str | None = None
    site: str | None = None
    sex: str | None = None
    position_unit: str = "slice"
    slice_width_mm: float | None = None
    cervix_position: float | None = None
    age_at_death: tuple[float, float] | None = None

    @property
    def individual(self) -> str:
        return self.individual_id or self.specimen_id


@dataclass
class Settings:
    age_sd: float = 2.0
    wear: str = "gaastra"
    m: dict[str, float | None] = field(default_factory=lambda: {"M1": 180.0, "M2": 168.0, "M3": 150.0})
    methods: tuple[str, ...] = METHODS
    qc: str = "archaeological"
    d15N_sd: float = 0.2
    sex: str = "unknown"
    n_age_draws: int = 200
    n_param_draws: int = 5
    seed: int = 42


def parse_age(text) -> tuple[float, float] | None:
    """'22', '20 to 24' or '20-24' as a (low, high) range in months. Empty gives None."""
    if text is None or str(text).strip() == "":
        return None
    s = str(text).replace(",", ".").replace("to", "-").replace("–", "-").replace("—", "-")
    parts = [p.strip() for p in s.split("-") if p.strip()]
    try:
        vals = [float(p) for p in parts]
    except ValueError:
        raise ValueError(f"Age at death '{text}' must be a number or a range such as 20 to 24")
    if len(vals) == 1:
        return vals[0], vals[0]
    if len(vals) != 2 or vals[0] > vals[1]:
        raise ValueError(f"Age at death '{text}' must be a number or a range such as 20 to 24")
    return vals[0], vals[1]


def tooth_to_dict(t: ToothInput) -> dict:
    d = dict(t.__dict__)
    d["slices"] = [dict(s.__dict__) for s in t.slices]
    d["age_at_death"] = list(t.age_at_death) if t.age_at_death else None
    return d


def tooth_from_dict(d: dict) -> ToothInput:
    d = dict(d)
    d["slices"] = [Slice(**s) for s in d["slices"]]
    d["age_at_death"] = tuple(d["age_at_death"]) if d.get("age_at_death") else None
    return ToothInput(**d)


def settings_from_dict(d: dict) -> Settings:
    known = Settings().__dict__
    unknown = set(d) - set(known)
    if unknown:
        raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")
    d = dict(d)
    if "methods" in d:
        d["methods"] = tuple(d["methods"])
    return Settings(**d)


SEXES = {"": None, "unknown": "unknown", "u": "unknown", "f": "female", "female": "female", "m": "male", "male": "male"}


def parse_sex(text) -> str | None:
    """unknown, female or male (f and m accepted). Empty gives None, meaning the Settings value is used."""
    key = str(text or "").strip().lower()
    if key not in SEXES:
        raise ValueError(f"sex '{text}' must be unknown, female or male")
    return SEXES[key]
