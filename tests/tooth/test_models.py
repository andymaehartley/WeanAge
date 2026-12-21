import numpy as np
import pytest

from weanage.tooth.models import METHODS, fit, milestones

T = np.linspace(-1, 24, 60)


def logistic_curve(t, mid=9.3, s=0.6, post=5.6, drop=2.6):
    return post + drop / (1 + np.exp((t - mid) / s))


def test_method_names():
    assert METHODS == ("Logistic", "Piecewise linear", "Exponential", "Two-phase", "Elbow (WEAN-style)")


def test_logistic_recovers_midpoint_and_completion():
    f = fit("Logistic", T, logistic_curve(T), 0.1)
    mid, comp = milestones(f, f.params)
    assert mid == pytest.approx(9.3, abs=0.05)
    assert comp == pytest.approx(9.3 + 0.6 * np.log(19), abs=0.1)


@pytest.mark.parametrize("name", METHODS)
def test_every_method_dates_a_clear_fall(name):
    f = fit(name, T, logistic_curve(T), 0.1)
    _, comp = milestones(f, f.params)
    # A quartic smooths a sharp fall, so the elbow lands later than the curve methods.
    assert 8.5 < comp < (16 if name.startswith("Elbow") else 13)


@pytest.mark.parametrize("name", METHODS)
def test_flat_profile_gives_no_age(name):
    f = fit(name, T, np.full_like(T, 6.0) + 0.05 * np.sin(T), 0.1)
    assert milestones(f, f.params) == (None, None)


def test_elbow_has_no_midpoint():
    f = fit("Elbow (WEAN-style)", T, logistic_curve(T), 0.1)
    assert milestones(f, f.params)[0] is None


def test_too_few_points_fails():
    with pytest.raises(ValueError, match="at least"):
        fit("Logistic", T[:4], logistic_curve(T[:4]), 0.1)


@pytest.mark.parametrize("name", METHODS)
def test_fall_under_2_permil_gives_no_age(name):
    f = fit(name, T, logistic_curve(T, drop=1.5), 0.1)
    assert milestones(f, f.params) == (None, None)
