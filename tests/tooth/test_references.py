import pytest

from weanage.tooth.references import natural_range, p_earlier, references


def test_p_earlier_range():
    assert p_earlier([9.5, 10.5], 9, 10) == pytest.approx(0.25)


def test_p_earlier_point():
    assert p_earlier([8, 9, 10, 12], 11.3, 11.3) == pytest.approx(0.75)


def test_unknown_sex_pools():
    assert natural_range("unknown") == (8.0, 11.0)


def test_sexes():
    assert natural_range("female") == (8.0, 9.0)
    assert natural_range("male") == (10.0, 11.0)


def test_bad_sex_fails():
    with pytest.raises(ValueError):
        natural_range("castrate")


def test_reference_list():
    assert [r.name for r in references("unknown")] == ["Balasse et al. 2001", "Reinhardt et al. 1978"]
