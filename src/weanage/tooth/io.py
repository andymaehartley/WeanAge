"""Spreadsheet import (.csv and .xlsx) and the data template."""
import csv
import io
import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from .age_model import REFERENCE_POINTS, STATUSES, schedule
from .analysis import tooth_geometry
from .data import Slice, ToothInput, parse_age, parse_sex

REQUIRED = ("specimen_id", "species", "tooth", "tooth_status", "position", "position_from",
            "slice_width_mm", "age_at_death_months", "d15N")
OPTIONAL = ("individual_id", "site", "sex", "position_unit", "cervix_position", "replicate",
            "d13C", "cn_ratio", "pct_C", "pct_N", "collagen_yield_pct")
EXPLAIN = {
    "specimen_id": "One tooth, for example SIC01-M2",
    "species": "cattle",
    "tooth": "M1, M2 or M3",
    "tooth_status": "complete, forming at death, root truncated, cusp missing or fragment",
    "position": "Slice number or mm from the point in position_from",
    "position_from": "cusp, cervix or apex",
    "slice_width_mm": "Height of each slice in mm, for example 1",
    "age_at_death_months": "A number or a range such as 20 to 24, the same for every tooth of an individual",
    "d15N": "Collagen δ15N, ‰ AIR",
    "individual_id": "Teeth with the same ID are joined into one timeline",
    "site": "Site name",
    "sex": "unknown, female or male",
    "position_unit": "slice or mm (slice if left empty)",
    "cervix_position": "Position of the cervix, in the same unit and from the same point",
    "replicate": "Repeat measurement number. Repeats of one slice are averaged",
    "d13C": "Collagen δ13C, ‰ VPDB",
    "cn_ratio": "Atomic C:N",
    "pct_C": "%C",
    "pct_N": "%N",
    "collagen_yield_pct": "Collagen yield, %",
}
TOOTH_FIELDS = ("species", "tooth", "tooth_status", "position_from", "slice_width_mm", "age_at_death_months",
                "individual_id", "site", "sex", "position_unit", "cervix_position")


def detect_format(text: str) -> tuple[str, str]:
    """(separator, decimal mark) of a delimited text file."""
    sep = csv.Sniffer().sniff(text.splitlines()[0] + "\n", delimiters=",;\t").delimiter
    cells = [c.strip() for line in text.splitlines()[1:] for c in line.split(sep)]
    decimal = "," if sep != "," and any(re.fullmatch(r"-?\d+,\d+", c) for c in cells) else "."
    return sep, decimal


def read_table(path: Path) -> tuple[list[str], list[list[str]]]:
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
        rows = [["" if v is None else str(v) for v in r] for r in ws.iter_rows(values_only=True)]
    elif path.suffix.lower() == ".csv":
        text = path.read_text(encoding="utf-8-sig")
        sep, decimal = detect_format(text)
        rows = list(csv.reader(io.StringIO(text), delimiter=sep))
        if decimal == ",":
            rows = [rows[0]] + [[re.sub(r"^(-?\d+),(\d+)$", r"\1.\2", c.strip()) for c in r] for r in rows[1:]]
    else:
        raise ValueError(f"{path.name} cannot be read. Use a .csv or .xlsx file")
    rows = [r for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise ValueError(f"{path.name} has no data rows")
    return [h.strip() for h in rows[0]], rows[1:]


def _key(name: str) -> str:
    """Lower case letters and digits only, without units or isotope scale names."""
    k = re.sub(r"[^a-z0-9]", "", name.lower().replace("δ", "d").split("(")[0])
    return re.sub(r"(air|vpdb)$", "", k)


def suggest_mapping(headings: list[str]) -> dict[str, str]:
    """Heading to template column, where the names match apart from case, symbols and units. Otherwise Ignore."""
    known = {_key(c): c for c in REQUIRED + OPTIONAL}
    out = {}
    for h in headings:
        k = _key(h)
        out[h] = known.get(k, "Ignore")
    return out


def _sex(v: str, spec: str, row: int, problems: list[str]) -> str | None:
    try:
        return parse_sex(v)
    except ValueError as e:
        problems.append(f"Row {row}: {spec} {e}")
        return None


def _num(v: str, col: str, row: int, problems: list[str]) -> float | None:
    if v is None or str(v).strip() == "":
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        problems.append(f"Row {row}: {col} '{v}' is not a number")
        return None


def apply_mapping(headings: list[str], rows: list[list[str]], mapping: dict[str, str]) -> list[ToothInput]:
    """Rows to teeth. Every problem is collected and raised together, each with its row number."""
    col = {}
    for h, target in mapping.items():
        if target != "Ignore":
            if target in col:
                raise ValueError(f"Two columns are matched to {target}")
            col[target] = headings.index(h)
    missing = [c for c in REQUIRED if c not in col]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    problems: list[str] = []
    teeth: dict[str, ToothInput] = {}
    for i, r in enumerate(rows, start=2):
        get = lambda c: r[col[c]].strip() if c in col and col[c] < len(r) else ""
        spec = get("specimen_id")
        if not spec:
            problems.append(f"Row {i}: specimen_id is empty")
            continue
        fields = {c: get(c) for c in TOOTH_FIELDS}
        try:
            age = parse_age(fields["age_at_death_months"])
        except ValueError as e:
            problems.append(f"Row {i}: {e}")
            age = None
        t = teeth.get(spec)
        if t is None:
            t = teeth[spec] = ToothInput(
                spec, fields["species"].lower(), fields["tooth"].upper(), fields["tooth_status"].lower(),
                fields["position_from"].lower(), [],
                individual_id=fields["individual_id"] or None, site=fields["site"] or None,
                sex=_sex(fields["sex"], spec, i, problems), position_unit=fields["position_unit"].lower() or "slice",
                slice_width_mm=_num(fields["slice_width_mm"], "slice_width_mm", i, problems),
                cervix_position=_num(fields["cervix_position"], "cervix_position", i, problems), age_at_death=age)
            t._fields = fields
        elif t._fields != fields:
            problems.append(f"Row {i}: {spec} has tooth details that differ from its first row")
        pos, d15n = _num(get("position"), "position", i, problems), _num(get("d15N"), "d15N", i, problems)
        if pos is None or d15n is None:
            if not any(p.startswith(f"Row {i}:") for p in problems):
                problems.append(f"Row {i}: position and d15N are required")
            continue
        t.slices.append(Slice(pos, d15n, *(_num(get(c), c, i, problems) for c in ("d13C", "cn_ratio", "pct_C", "pct_N", "collagen_yield_pct")),
                              replicate=get("replicate") or None))
    for t in teeth.values():
        del t._fields
        problems += tooth_problems(t)
    if problems:
        raise ValueError("\n".join(problems))
    return list(teeth.values())


def tooth_problems(t: ToothInput) -> list[str]:
    """Problems that would stop a tooth being dated, found at import rather than at analysis."""
    out = []
    try:
        schedule(t.tooth, t.species)
    except ValueError as e:
        out.append(f"{t.specimen_id}: {e}")
    if t.status not in STATUSES:
        out.append(f"{t.specimen_id}: tooth status '{t.status}' must be one of {', '.join(STATUSES)}")
    if t.position_from not in REFERENCE_POINTS:
        out.append(f"{t.specimen_id}: position_from '{t.position_from}' must be cusp, cervix or apex")
    if t.age_at_death is None:
        out.append(f"{t.specimen_id} needs an age at death")
    try:
        tooth_geometry(t)
    except ValueError as e:
        out.append(str(e))
    return out


def write_template(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    ws.append(list(REQUIRED + OPTIONAL))
    for cell in ws[1][: len(REQUIRED)]:
        cell.font = Font(bold=True)  # required columns are bold, and listed on the Columns sheet
    cols = wb.create_sheet("Columns")
    cols.append(["Column", "Required", "Meaning"])
    for c in REQUIRED + OPTIONAL:
        cols.append([c, "Yes" if c in REQUIRED else "No", EXPLAIN[c]])
    wb.save(path)
