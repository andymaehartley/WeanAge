"""Report (HTML), estimates (CSV) and project file (JSON)."""
import csv
import html
import io
import json
from pathlib import Path

from .data import Settings, ToothInput, settings_from_dict, tooth_from_dict, tooth_to_dict

PROJECT_VERSION = 1

SOURCES = [
    "Balasse M, Bocherens H, Mariotti A, Ambrose SH (2001) J. Archaeol. Sci. 28: 235-245.",
    "Brown WAB, Christofferson PV, Massler M, Weiss MB (1960) Postnatal tooth development in cattle. "
    "Am. J. Vet. Res. 21: 7-34. The M1 crown start of -1.25 months is derived from its text.",
    "Cornevin C, Lesbre F-X (1894) Traité de l'âge des animaux domestiques d'après les dents et les productions "
    "épidermiques. J.-B. Baillière et Fils, Paris. Wear rate of 1.5 to 2 mm per year, p. 267.",
    "Gaastra JS (2016) The Quadratic Crown Height Method and bovidae. J. Archaeol. Sci. Reports 10: 172-190. "
    "M = 180 (M1), 168 (M2) and 150 (M3), and the 62 mm M2 baseline, are derived from its tables.",
    "Jones GG, Sadler P (2012a) A review of published sources for age at death in cattle. "
    "Environmental Archaeology 17: 1-10.",
    "Jones GG, Sadler P (2012b) Age at death in cattle: methods, older cattle and known-age reference material. "
    "Environmental Archaeology 17: 11-28.",
    "Reinhardt V, Mutiso FM, Reinhardt A (1978) Social behaviour and social relationships between female and male "
    "prepubertal bovine calves (Bos indicus). Appl. Anim. Ethol. 4: 43-54.",
    "Collagen quality limits from DeNiro 1985, van Klinken 1999 and Guiry and Szpak 2020.",
]


def _f(x, nd=1):
    return "none" if x is None else f"{x:.{nd}f}"


def _range(a, b):
    return "none" if a is None or b is None else f"{_f(a)} to {_f(b)}"


def _table(caption, head, rows):
    th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><caption>{html.escape(caption)}</caption><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def methods_paragraph(settings: Settings) -> str:
    wear = ("Crown height lost to wear was estimated with the curve of Gaastra (2016), using values of M derived "
            "from that paper's tables" if settings.wear == "gaastra" else
            "Crown height lost to wear was estimated from the years since eruption (Jones and Sadler 2012b) at "
            "1.5 to 2 mm per year (Cornevin and Lesbre 1894)")
    # verified: 3 to 3.5‰ per trophic step, calf above mother, Balasse et al. 2001 p. 236. Stated only, not used.
    return (f"Dentine slice positions were converted to ages at formation with the mandibular molar schedule of "
            f"Brown et al. (1960), dating the crown from cusp to cervix and the root from cervix to apex. {wear}. "
            f"Age-model uncertainty was represented by a shared shift with a standard deviation of "
            f"{settings.age_sd:g} months. Weaning curves ({', '.join(settings.methods)}) were fitted to δ15N, "
            f"and the midpoint and completion (95% of the fall) were read from each. A fall smaller than 2‰ was "
            f"not treated as weaning. Suckling calves are expected to sit about 3 to 3.5‰ above their mothers, one "
            f"trophic step (Balasse et al. 2001). Intervals come from "
            f"{settings.n_age_draws * settings.n_param_draws} draws combining age-model and fit uncertainty.")


def report_html(results: list[dict], settings: Settings, validation: dict, figures: dict) -> str:
    parts = ["<!doctype html><meta charset='utf-8'><title>WeanAge report</title>",
             "<style>body{font:14px/1.5 system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px}"
             "table{border-collapse:collapse;border-block:1px solid #000;margin:12px 0}"
             "th{border-bottom:1px solid #000;font-weight:normal;text-align:left;padding:3px 12px 3px 0}"
             "td{padding:3px 12px 3px 0}caption{text-align:left;font-weight:600}svg{max-width:640px;display:block;margin:12px 0}</style>",
             "<h1>WeanAge report</h1>"]
    for r in results:
        h = r["headline"]
        parts.append(f"<h2>{html.escape(r['individual'])}, {', '.join(r['teeth'])}</h2>")
        parts.append(_table("Table 1. Weaning milestones, logistic fit", ["Milestone", "Age (months)", "95% interval"],
                            [["Midpoint", _f(h["midpoint"]), _range(h['mid_low'], h['mid_high'])],
                             ["Completion", _f(h["completion"]), _range(h['low'], h['high'])]]))
        parts.append(_table("Table 2. Comparison with reference weaning ages",
                            ["Reference", "Type", "Range (months)", "P(earlier)"],
                            [[x["name"], x["kind"], f"{x['low']:g} to {x['high']:g}",
                              _f(r["probabilities"].get(x["name"]), 2)] for x in r["references"]]))
        parts.append(_table("Table 3. Completion by method, with error on known-age animals",
                            ["Method", "Completion", "95% interval", "Error", "Bias"],
                            [[m["name"], _f(m["completion"]), _range(m['low'], m['high']),
                              _f((validation.get(m["name"]) or (None, None))[0]),
                              _f((validation.get(m["name"]) or (None, None))[1])] for m in r["methods"]]))
        for fig in ("fig1", "fig2"):
            if figures.get(r["individual"], {}).get(fig):
                parts.append(figures[r["individual"]][fig])
        parts.append("<h3>Warnings</h3><ol>" + "".join(f"<li>{html.escape(w)}</li>" for w in r["warnings"]) + "</ol>")
        parts.append("<h3>Notes</h3><ol>" + "".join(f"<li>{html.escape(n)}</li>" for n in r["notes"]) + "</ol>")
    parts.append("<h2>Settings</h2>" + _table("", ["Setting", "Value"],
                                              [[k, json.dumps(v)] for k, v in settings.__dict__.items()]))
    parts.append(f"<h2>Methods</h2><p>{html.escape(methods_paragraph(settings))}</p>")
    parts.append(_table("Sources", ["Source"], [[s] for s in SOURCES]))
    return "".join(parts)


def estimates_csv(results: list[dict], validation: dict) -> str:
    refs = sorted({x["name"] for r in results for x in r["references"]})
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["individual_id", "method", "midpoint", "completion", "low", "high", "error", "bias"] + [f"p_{n}" for n in refs])
    for r in results:
        for m in r["methods"]:
            err, bias = validation.get(m["name"]) or (None, None)
            p = [r["probabilities"].get(n, "") if m["name"] == "Logistic" else "" for n in refs]
            w.writerow([r["individual"], m["name"], m["midpoint"], m["completion"], m["low"], m["high"], err, bias] + p)
    return out.getvalue()


def project_dict(teeth: list[ToothInput], settings: Settings) -> dict:
    return {"weanage_project": PROJECT_VERSION, "teeth": [tooth_to_dict(t) for t in teeth],
            "settings": dict(settings.__dict__, methods=list(settings.methods))}


def project_from_dict(d: dict) -> tuple[list[ToothInput], Settings]:
    if d.get("weanage_project") != PROJECT_VERSION:
        raise ValueError("This is not a WeanAge project file, or it is from a different version")
    return [tooth_from_dict(t) for t in d["teeth"]], settings_from_dict(d["settings"])


def save_project(path: Path, teeth: list[ToothInput], settings: Settings) -> None:
    Path(path).write_text(json.dumps(project_dict(teeth, settings), ensure_ascii=False), encoding="utf-8")


def load_project(path: Path) -> tuple[list[ToothInput], Settings]:
    return project_from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
