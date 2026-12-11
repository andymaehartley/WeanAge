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


def test_filled_template_imports(tmp_path):
    write_template(tmp_path / "t.xlsx")
    wb = openpyxl.load_workbook(tmp_path / "t.xlsx")
    ws = wb["Data"]
    head = [c.value for c in ws[1]]
    for r in ROWS:
        d = dict(zip(HEAD.split(","), r.split(",")))
        ws.append([d.get(h, "") for h in head])
    wb.save(tmp_path / "t.xlsx")
    (t,) = load(tmp_path / "t.xlsx")
    assert len(t.slices) == 2


def test_case_is_normalised(tmp_path):
    rows = [r.replace("cattle", "Cattle").replace("M2", "m2").replace("complete", "Complete").replace("cusp", "CUSP") for r in ROWS]
    (t,) = load(write(tmp_path, "e.csv", "\n".join([HEAD] + rows)))
    assert (t.species, t.tooth, t.status, t.position_from) == ("cattle", "M2", "complete", "cusp")


def test_unknown_status_named_at_import(tmp_path):
    p = write(tmp_path, "f.csv", "\n".join([HEAD] + [r.replace("complete", "finished") for r in ROWS]))
    with pytest.raises(ValueError, match="T1.*finished"):
        load(p)


def test_missing_cervix_caught_at_import(tmp_path):
    rows = [r.rsplit(",", 2)[0] + ",," + r.rsplit(",", 1)[1] for r in ROWS]
    p = write(tmp_path, "g.csv", "\n".join([HEAD] + rows))
    with pytest.raises(ValueError, match="T1 needs a cervix position"):
        load(p)


def test_en_dash_age_range_accepted(tmp_path):
    rows = [r.replace(",22,", ",20–24,") for r in ROWS]
    (t,) = load(write(tmp_path, "h.csv", "\n".join([HEAD] + rows)))
    assert t.age_at_death == (20, 24)


def test_sex_abbreviations_normalised(tmp_path):
    head = HEAD + ",sex"
    (t,) = load(write(tmp_path, "i.csv", "\n".join([head] + [r + ",F" for r in ROWS])))
    assert t.sex == "female"


def test_bad_sex_named_at_import(tmp_path):
    head = HEAD + ",sex"
    with pytest.raises(ValueError, match="T1.*sex"):
        load(write(tmp_path, "j.csv", "\n".join([head] + [r + ",castrate" for r in ROWS])))
