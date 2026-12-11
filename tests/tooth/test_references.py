import pytest

from weanage.tooth.references import natural_range, p_earlier, references


def test_p_earlier_range():
    assert p_earlier([9.5, 10.5], 9, 10) == pytest.approx(0.25)


def test_p_earlier_point():
    assert p_earlier([8, 9, 10, 12], 11.3, 11.3) == pytest.approx(0.75)


def test_unknown_sex_pools():
    assert natural_range("unknown") == (8.8, 11.3)


def test_sexes():
    assert natural_range("female") == (8.8, 8.8)
    assert natural_range("male") == (11.3, 11.3)


def test_bad_sex_fails():
    with pytest.raises(ValueError):
        natural_range("castrate")


def test_reference_list_carries_status():
    refs = references("unknown")
    assert [(r.name, r.status) for r in refs] == [("Balasse et al. 2001", "verified"), ("Reinhardt and Reinhardt 1981", "unverified")]
