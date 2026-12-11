import numpy as np
import pytest

from weanage.tooth.data import Settings
from weanage.tooth.validation import KnownAgeAnimal, check_methods, read_known_age_csv


def animal(spec, mid, known):
    t = np.linspace(-1, 24, 50)
    y = 5.6 + 2.6 / (1 + np.exp((t - mid) / 0.6))
    return KnownAgeAnimal(spec, known, known, list(zip(t, y)))


def test_error_and_bias():
    k = np.log(19) * 0.6
    animals = [animal("A", 10.0 - k, 10.0), animal("B", 11.0 - k, 11.0)]
    err, bias = check_methods(animals, Settings())["Logistic"]
    assert err == pytest.approx(0, abs=0.1)
    assert bias == pytest.approx(0, abs=0.1)


def test_no_animals_fails():
    with pytest.raises(ValueError, match="known-age"):
        check_methods([], Settings())


def test_read_csv(tmp_path):
    p = tmp_path / "k.csv"
    p.write_text("specimen_id,known_weaning_low,known_weaning_high,age_months,d15N\nA,9,10,1,8\nA,9,10,2,7.9\n")
    (a,) = read_known_age_csv(p)
    assert (a.spec, a.known_low, a.known_high, a.samples) == ("A", 9, 10, [(1, 8), (2, 7.9)])
