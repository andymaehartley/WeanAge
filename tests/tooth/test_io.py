import openpyxl
import pytest

from weanage.tooth.io import REQUIRED, apply_mapping, detect_format, read_table, suggest_mapping, write_template

HEAD = "specimen_id,species,tooth,tooth_status,position,position_from,slice_width_mm,age_at_death_months,cervix_position,d15N"
ROWS = ["T1,cattle,M2,complete,1,cusp,1,22,16,8.1", "T1,cattle,M2,complete,2,cusp,1,22,16,7.95"]


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def load(path):
    head, rows = read_table(path)
    return apply_mapping(head, rows, suggest_mapping(head))


def test_semicolon_and_decimal_comma_match(tmp_path):
    a = write(tmp_path, "a.csv", "\n".join([HEAD] + ROWS))
    semi = [HEAD.replace(",", ";")] + [r.replace(",", ";").replace("8.1", "8,1").replace("7.95", "7,95") for r in ROWS]
    b = write(tmp_path, "b.csv", "\n".join(semi))
    assert load(a) == load(b)


def test_detect_format():
    assert detect_format("a;b\n1,5;2,5\n") == (";", ",")
    assert detect_format("a,b\n1.5,2.5\n") == (",", ".")


def test_missing_required_column_named(tmp_path):
    p = write(tmp_path, "c.csv", "specimen_id,species\nX,cattle\n")
    with pytest.raises(ValueError, match="d15N"):
        load(p)


def test_bad_rows_reported_with_numbers(tmp_path):
    p = write(tmp_path, "d.csv", "\n".join([HEAD, ROWS[0], ROWS[1].replace("7.95", "x")]))
    with pytest.raises(ValueError, match="Row 3"):
        load(p)


def test_mapping_matches_lab_headings():
    m = suggest_mapping(["Sample", "δ15N AIR (‰)", "Comments"])
    assert m["δ15N AIR (‰)"] == "d15N" and m["Comments"] == "Ignore"


def test_template_has_required_first(tmp_path):
    write_template(tmp_path / "t.xlsx")
    wb = openpyxl.load_workbook(tmp_path / "t.xlsx")
    assert [c.value for c in wb["Data"][1]][: len(REQUIRED)] == list(REQUIRED)
    assert "Columns" in wb.sheetnames


def test_xlsx_reads(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(HEAD.split(","))
    for r in ROWS:
        ws.append([float(x) if x.replace(".", "").isdigit() else x for x in r.split(",")])
    wb.save(tmp_path / "x.xlsx")
    (t,) = load(tmp_path / "x.xlsx")
    assert t.tooth == "M2" and [s.d15N for s in t.slices] == [8.1, 7.95]
