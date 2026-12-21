import numpy as np
import pytest

from weanage.tooth.analysis import analyse_individual, tooth_geometry
from weanage.tooth.data import Settings, Slice, ToothInput
from weanage.tooth.example import simulated_example


def fast(**kw):
    return Settings(wear="linear", n_age_draws=30, n_param_draws=3, **kw)


def test_geometry_from_cusp_slices():
    t = ToothInput("A", "cattle", "M2", "complete", "cusp", [Slice(i, 7) for i in range(1, 39)],
                   slice_width_mm=1, cervix_position=16)
    pos, cervix, total = tooth_geometry(t)
    assert pos[0] == 0.5 and cervix == 15.5 and total == 38


def test_slices_from_cervix_must_be_mm():
    t = ToothInput("A", "cattle", "M2", "complete", "cervix", [Slice(1, 7)], slice_width_mm=1)
    with pytest.raises(ValueError, match="mm"):
        tooth_geometry(t)


def test_slice_width_required():
    t = ToothInput("A", "cattle", "M2", "complete", "cusp", [Slice(1, 7)], cervix_position=1)
    with pytest.raises(ValueError, match="slice width"):
        tooth_geometry(t)


def test_logistic_recovers_simulated_midpoint():
    r = analyse_individual(simulated_example(), fast(age_sd=0.01))
    assert r["headline"]["midpoint"] == pytest.approx(9.3, abs=0.6)


def test_spread_covers_all_methods():
    r = analyse_individual(simulated_example(), fast())
    done = [m["completion"] for m in r["methods"] if m["completion"] is not None]
    assert r["spread"] == pytest.approx([min(done), max(done)])


def test_probabilities_for_both_references():
    r = analyse_individual(simulated_example(), fast())
    assert set(r["probabilities"]) == {"Balasse et al. 2001", "Reinhardt et al. 1978"}
    assert all(0 <= p <= 1 for p in r["probabilities"].values())


def test_m3_root_in_young_animal_warns():
    r = analyse_individual(simulated_example(age_at_death=(20, 24)), fast())
    assert any("M3 root" in w for w in r["warnings"])


def test_missing_age_at_death_blocks():
    teeth = simulated_example()
    for t in teeth:
        t.age_at_death = None
    with pytest.raises(ValueError, match="age at death"):
        analyse_individual(teeth, fast())


def test_gaastra_with_m3_runs():
    r = analyse_individual(simulated_example(), Settings(n_age_draws=10, n_param_draws=2))
    assert r["headline"]["completion"] is not None


def test_gaastra_without_m3_runs():
    teeth = [t for t in simulated_example() if t.tooth != "M3"]
    r = analyse_individual(teeth, Settings(n_age_draws=10, n_param_draws=2))
    assert r["headline"]["completion"] is not None


def test_conflicting_death_ages_fail():
    teeth = simulated_example()
    teeth[0].age_at_death = (30, 30)
    with pytest.raises(ValueError, match="different ages at death"):
        analyse_individual(teeth, fast())


def test_replicates_are_averaged():
    teeth = simulated_example()
    t = teeth[1]
    first = t.slices[0]
    t.slices.append(Slice(first.position, first.d15N + 1.0, replicate="2"))
    r = analyse_individual(teeth, fast())
    pts = [p for p in r["points"] if p["tooth"] == "M2"]
    assert len(pts) == len({p["age"] for p in pts})


def test_logistic_failure_gives_reason():
    teeth = simulated_example()[:1]
    teeth[0].slices = teeth[0].slices[:5]
    with pytest.raises(ValueError, match="at least 7 dated samples"):
        analyse_individual(teeth, fast())


def test_gaastra_needs_m_only_for_teeth_present():
    teeth = [t for t in simulated_example() if t.tooth != "M3"]
    s = Settings(m={"M1": 180.0, "M2": 168.0, "M3": None}, n_age_draws=10, n_param_draws=2)
    assert any("M1 180, M2 168 months" in n for n in analyse_individual(teeth, s)["notes"])


def test_archaeological_nitrogen_minimum_is_4_5():
    from weanage.tooth.analysis import _passes_qc
    assert _passes_qc(Slice(1, 7, pct_N=4.6), "archaeological")
    assert not _passes_qc(Slice(1, 7, pct_N=4.4), "archaeological")


def test_any_section_width_and_every_other_section():
    t = ToothInput("A", "cattle", "M2", "complete", "cusp", [Slice(i, 7) for i in range(1, 20, 2)],
                   slice_width_mm=2, cervix_position=9)
    pos, cervix, total = tooth_geometry(t)
    assert pos[:3] == [1.0, 5.0, 9.0] and cervix == 17.0 and total == 38
