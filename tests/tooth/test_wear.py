import pytest

from weanage.tooth.wear import gaastra_loss, linear_loss

M = {"M1": 180, "M2": 168}


def test_gaastra_m1_at_22_months():
    assert gaastra_loss("M1", 22, M) == pytest.approx(15.401, abs=1e-3)


def test_gaastra_m2_at_22_months():
    assert gaastra_loss("M2", 22, M) == pytest.approx(5.803, abs=1e-3)


def test_no_wear_before_roots_form():
    assert gaastra_loss("M1", 6, M) == 0
    assert linear_loss("M3", 20) == 0


def test_linear_m1():
    assert linear_loss("M1", 22) == pytest.approx(2.4791667)


def test_m3_gaastra_quadratic():
    # Gaastra's M3 formula after Klein et al. 1983: age = M * ((CH - CH0) / CH0)^2 + ERF
    loss = gaastra_loss("M3", 30, {"M3": 150})
    assert loss > 0
    assert 150 * (loss / 65.5) ** 2 + 26 == pytest.approx(30)


def test_m3_gaastra_needs_m():
    with pytest.raises(ValueError, match="Fill in M for M3"):
        gaastra_loss("M3", 30, M)


def test_missing_age_at_death_blocks():
    with pytest.raises(ValueError, match="age at death"):
        linear_loss("M1", None)
    with pytest.raises(ValueError, match="age at death"):
        gaastra_loss("M1", None, M)


def test_missing_m_blocks():
    with pytest.raises(ValueError, match="M for M2"):
        gaastra_loss("M2", 22, {"M1": 180})
