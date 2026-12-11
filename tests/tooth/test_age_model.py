import pytest

from weanage.tooth.age_model import slice_ages


def test_m2_crown_ends():
    a = slice_ages("M2", [0, 16], "cusp", 16, 38, "complete", 0, 22)
    assert a == pytest.approx([1.0, 12.5])


def test_m2_root_middle():
    assert slice_ages("M2", [27], "cusp", 16, 38, "complete", 0, 22)[0] == pytest.approx(18.5)


def test_wear_shifts_crown():
    assert slice_ages("M2", [0], "cusp", 16, 38, "complete", 2, 22)[0] == pytest.approx(2.2777778)


def test_m1_birth_offset():
    assert slice_ages("M1", [0], "cusp", 9, 26, "complete", 0, 22)[0] == pytest.approx(-1.25)


def test_truncated_root_undated():
    assert slice_ages("M3", [20], "cusp", 18, 24, "root truncated", 0, 22) == [None]


def test_forming_uses_death_age():
    assert slice_ages("M3", [24], "cusp", 18, 24, "forming at death", 0, 30)[0] == pytest.approx(30)


def test_from_cervix_and_apex_match_cusp():
    cusp = slice_ages("M2", [4, 27], "cusp", 16, 38, "complete", 0, 22)
    assert slice_ages("M2", [12, -11], "cervix", 16, 38, "complete", 0, 22) == pytest.approx(cusp)
    assert slice_ages("M2", [34, 11], "apex", 16, 38, "complete", 0, 22) == pytest.approx(cusp)


def test_cusp_missing_leaves_crown_undated():
    a = slice_ages("M2", [4, 27], "cusp", 16, 38, "cusp missing", 0, 22)
    assert a[0] is None and a[1] == pytest.approx(18.5)


def test_unknown_tooth_fails():
    with pytest.raises(ValueError, match="No growth table for cattle P2"):
        slice_ages("P2", [0], "cusp", 5, 10, "complete", 0, 22)


def test_fragment_fails():
    with pytest.raises(ValueError, match="fragment"):
        slice_ages("M2", [0], "cusp", 16, 38, "fragment", 0, 22)


def test_forming_needs_death_age():
    with pytest.raises(ValueError, match="age at death"):
        slice_ages("M3", [24], "cusp", 18, 24, "forming at death", 0, None)
