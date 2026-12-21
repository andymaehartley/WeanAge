import csv

from weanage.tooth.analysis import analyse_individual
from weanage.tooth.data import Settings
from weanage.tooth.example import simulated_example
from weanage.tooth.exports import estimates_csv, load_project, report_html, save_project

S = Settings(wear="linear", n_age_draws=10, n_param_draws=2)


def test_report_lists_sources_without_status():
    r = analyse_individual(simulated_example(), S)
    html = report_html([r], S, {}, {})
    assert "Brown WAB" in html and "Table 3" in html and "verified" not in html


def test_cornevin_cited_from_the_original():
    r = analyse_individual(simulated_example(), S)
    html = report_html([r], S, {}, {})
    assert "Lesbre F-X" in html and "p. 267" in html and "as cited by" not in html


def test_estimates_one_row_per_method():
    r = analyse_individual(simulated_example(), S)
    rows = list(csv.DictReader(estimates_csv([r], {}).splitlines()))
    assert len(rows) == 5 and rows[0]["individual_id"] == "SIC01" and "p_Balasse et al. 2001" in rows[0]


def test_project_round_trip(tmp_path):
    teeth = simulated_example()
    save_project(tmp_path / "p.weanage", teeth, S)
    assert load_project(tmp_path / "p.weanage") == (teeth, S)


def test_methods_paragraph_states_mother_offset_and_minimum_fall():
    from weanage.tooth.exports import methods_paragraph
    text = methods_paragraph(S)
    assert "3 to 3.5‰ above their mothers" in text and "smaller than 2‰" in text
