import csv

from weanage.tooth.analysis import analyse_individual
from weanage.tooth.data import Settings
from weanage.tooth.example import simulated_example
from weanage.tooth.exports import estimates_csv, load_project, report_html, save_project

S = Settings(wear="linear", n_age_draws=10, n_param_draws=2)


def test_report_lists_status_of_values():
    r = analyse_individual(simulated_example(), S)
    html = report_html([r], S, {}, {})
    assert "derived" in html and "unverified" in html and "Brown et al. 1960" in html and "Table 3" in html


def test_estimates_one_row_per_method():
    r = analyse_individual(simulated_example(), S)
    rows = list(csv.DictReader(estimates_csv([r], {}).splitlines()))
    assert len(rows) == 5 and rows[0]["individual_id"] == "SIC01" and "p_Balasse et al. 2001" in rows[0]


def test_project_round_trip(tmp_path):
    teeth = simulated_example()
    save_project(tmp_path / "p.weanage", teeth, S)
    assert load_project(tmp_path / "p.weanage") == (teeth, S)
