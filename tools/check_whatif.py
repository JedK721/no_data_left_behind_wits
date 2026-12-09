"""Check that the What-if page reproduces the notebook's own numbers.

app/lib/models.py re-implements three notebook calculations so the sliders can re-run them:
MODEL 2B scenario effects, MODEL 4 damage_under() and MODEL 5 simulate_years(). This script feeds them the
notebook's own scenarios and compares the results with the tables the notebook exported. If someone changes those
calculations in the notebook, this fails and shows which numbers moved.

Usage: .venv/bin/python tools/check_whatif.py
"""
import logging
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
logging.getLogger("streamlit").setLevel(logging.ERROR)          # cache warnings outside a running app

from lib import artifacts as art  # noqa: E402
from lib import models  # noqa: E402

failures = 0


def compare(label: str, ours: float, notebook: float, tolerance: float):
    global failures
    ok = abs(ours - notebook) <= tolerance
    failures += not ok
    print(f"{'OK ' if ok else 'ERR'} {label:62s} dashboard {ours:14,.4f}   notebook {notebook:14,.4f}")


# ---------- MODEL 2B: scenario effects (percentage points) ----------
print("MODEL 2B escalation what-if, change in destructive risk on the test protests (pp)")
drivers = art.table("escalation_drivers").set_index("index")["change in destructive risk (percentage points)"]
scenarios = {
    "Management engages students before the protest (vs not)": ({"engaged_share": 1.0}, {"engaged_share": 0.0}),
    "One more earlier report of the same grievance": ({"add": {"grievance_previous_reports": 1}}, {}),
    "Acknowledgement takes 7 days longer": ({"add": {"days_to_acknowledgement": 7}}, {}),
    "Funding delays last 7 days longer on average": ({"add": {"average_funding_delay_days": 7}}, {}),
    "100 more financially excluded students": ({"add": {"financially_excluded_students": 100}}, {}),
    "Twice as many students affected (protest size)": ({"size_factor": 2.0}, {}),
    "Registration season Jan-Apr (vs rest of year)": ({"season": "all"}, {"season": "none"}),
}
for label, (change, baseline) in scenarios.items():
    _, changed, _ = models.escalation_risk(change)
    _, base, _ = models.escalation_risk(baseline)
    compare(label, 100 * (changed - base), drivers[label], 1e-6)

# ---------- MODEL 4: Bayesian network scenarios ----------
print("\nMODEL 4 Bayesian network scenarios")
bn = art.table("bn_scenarios").set_index("index")
bn_cases = {
    "Status quo (what happened)": (None, None),
    "No engagement anywhere": ({"No engagement": 1.0}, None),
    "Engage every grievance before a protest": ({"Engagement only": 1.0}, None),
    "Mediate every grievance before a protest": ({"Mediation": 1.0}, None),
    "Cut funding delays to 'Short' everywhere": (None, {"Funding delay": "Short"}),
    "Resolve repeat grievances (all 'New')": (None, {"Repeat grievance": "New"}),
    "Combined: mediate + short delays + no repeats": ({"Mediation": 1.0}, {"Funding delay": "Short", "Repeat grievance": "New"}),
}
for label, (action, conditions) in bn_cases.items():
    if label not in bn.index:
        print(f"--  {label}: not in the notebook's table any more")
        continue
    result = models.bn_summary(models.bn_damage_mix(action, conditions))
    compare(f"{label[:44]}: P(destructive)", result["P(destructive)"], bn.loc[label, "P(destructive)"], 1e-9)
    compare(f"{label[:44]}: saving R m/yr", result["national saving per year (R m)"], bn.loc[label, "national saving per year (R m)"], 1e-6)

# ---------- MODEL 5: annual loss simulation ----------
print("\nMODEL 5 annual insured loss (R m), same seed and number of years as the notebook")
params = art.json_file("actuarial_params")
risk = art.table("actuarial_risk").set_index("index")
years = int(params["simulated_years"])
z = params["credibility_z"]
loss_cases = {"Synthetic data only": (1.0, 0.0), "With real-data credibility (main)": (1.0, z),
              "Credibility + mediate every grievance": (params["mediation_multiplier"], z)}
for label, (frequency, credibility) in loss_cases.items():
    ours = models.risk_measures(models.simulate_losses(frequency, credibility, years))
    compare(f"{label}: expected", ours["Expected"], risk.loc[label, "expected (R m)"], 1e-6)
    compare(f"{label}: 1-in-200", ours["1-in-200 year (VaR 99.5%)"], risk.loc[label, "1-in-200 year VaR 99.5% (R m)"], 1e-6)
compare("tail factor rebuilt from Z", float(np.exp(z * (params["real_large_log_mean"] - params["synthetic_log_mean"]))),
        params["tail_factor"], 1e-9)

print(f"\n{'All What-if numbers match the notebook.' if not failures else f'{failures} number(s) differ from the notebook.'}")
sys.exit(1 if failures else 0)
