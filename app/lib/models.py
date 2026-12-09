"""Live what-if calculations that reuse the notebook's fitted models exactly (no new modelling here).

- escalation_risk: Model 3b driver model (fitted sklearn pipeline) on the unseen test protests
- bn_damage_mix:   Model 1a damage_under(), same algorithm, on the exported probability tables
- simulate_losses: Model 1b simulate_years(), same algorithm, on the exported parameters
"""
import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

from . import artifacts as art


# ---------- Model 3b: escalation what-if ----------
def escalation_risk(edits: dict, university: str | None = None) -> tuple[float, float, int]:
    """Mean predicted P(destructive) over test protests, as recorded vs with edits. Returns (baseline, edited, n)."""
    driver = art.model("escalation_driver_model")
    columns = art.json_file("escalation_model_columns")
    base = art.table("escalation_whatif_base")
    if university:
        base = base[base["university_id"] == university]
    frame = base[columns["columns"]].copy()
    for column in columns["categorical"]:
        frame[column] = frame[column].astype(str)
    baseline = driver.predict_proba(frame)[:, 1].mean()

    def predict(edited_frame):
        return driver.predict_proba(edited_frame)[:, 1].mean()

    edited = frame.copy()
    for column, change in edits.get("add", {}).items():
        edited[column] = (edited[column] + change).clip(lower=0)
    if edits.get("size_factor", 1.0) != 1.0:
        edited["log_students_affected"] = np.log1p(np.expm1(edited["log_students_affected"]) * edits["size_factor"])
    if edits.get("season") == "all":
        edited["month"] = np.resize(["1", "2", "3", "4"], len(edited))
    elif edits.get("season") == "none":
        edited["month"] = np.resize([str(m) for m in range(5, 13)], len(edited))

    engaged_share = edits.get("engaged_share")            # None = as recorded; else mix "all engaged" and "none engaged"
    if engaged_share is None:
        result = predict(edited)
    else:
        with_engagement, without = edited.copy(), edited.copy()
        for column in columns["engagement_columns"]:
            with_engagement[column] = "True"
            without[column] = "False"
        result = engaged_share * predict(with_engagement) + (1 - engaged_share) * predict(without)
    return float(baseline), float(result), len(frame)


def recorded_engagement_share(university: str | None = None) -> float:
    base = art.table("escalation_whatif_base")
    if university:
        base = base[base["university_id"] == university]
    return float((base["engaged_before_protest"].astype(str) == "True").mean())


# ---------- Model 1a: Bayesian network what-if ----------
def bn_damage_mix(action_mix: dict | None = None, set_conditions: dict | None = None) -> np.ndarray:
    """Damage distribution [None, Minor, Moderate, Severe] for a population with the observed mix of conditions.

    action_mix=None -> status quo (action follows the learned table). Otherwise a dict {action: share} applied as do(),
    i.e. the arrows into the action are cut (same as the notebook's damage_under, generalised to a mix of actions).
    """
    meta = art.json_file("bn_meta")
    states = meta["node_states"]
    damage_values = art.array("bn_damage_values")
    action_values = art.array("bn_action_values")
    population = art.table("bn_population").copy()
    conditions = ["Season", "Funding delay", "Repeat grievance", "SRC involved"]
    for node, state in (set_conditions or {}).items():
        population[node] = state
    population = population.groupby(conditions, as_index=False)["share"].sum()

    def flat_index(parents, condition):
        return np.ravel_multi_index(tuple(states[p].index(condition[p]) for p in parents), tuple(len(states[p]) for p in parents))

    mix_total = np.zeros(len(states["Damage"]))
    for row in population.itertuples(index=False):
        condition = dict(zip(conditions, row[:4]))
        share = row[4]
        if action_mix is None:
            action_shares = action_values[:, flat_index(meta["action_parents"], condition)]
        else:
            action_shares = np.array([action_mix.get(state, 0.0) for state in states["Action before protest"]])
        for action_state, action_share in zip(states["Action before protest"], action_shares):
            if action_share == 0:
                continue
            condition["Action before protest"] = action_state
            mix_total += share * action_share * damage_values[:, flat_index(meta["damage_parents"], condition)]
    return mix_total


def bn_summary(mix: np.ndarray) -> dict:
    meta = art.json_file("bn_meta")
    cost = np.array([meta["cost_per_damage_level"][s] for s in meta["node_states"]["Damage"]])
    status_quo = bn_damage_mix()
    per_protest = mix @ cost
    return {"P(destructive)": 1 - mix[0], "P(severe)": mix[3], "loss per protest (R)": per_protest,
            "national saving per year (R m)": (status_quo @ cost - per_protest) * meta["protests_per_year"] / 1e6,
            "status quo P(destructive)": 1 - status_quo[0]}


# ---------- Model 1b: actuarial simulation ----------
@st.cache_data(show_spinner=False)
def simulate_losses(frequency_multiplier: float, credibility_z: float, years: int, seed: int = 42) -> np.ndarray:
    p = art.json_file("actuarial_params")
    body = art.array("actuarial_body_losses")
    tail_factor = float(np.exp(credibility_z * (p["real_large_log_mean"] - p["synthetic_log_mean"])))
    rng = np.random.default_rng(seed)
    mean_count = p["recent_level"] * frequency_multiplier
    k = p["dispersion_k"]
    counts = rng.negative_binomial(k, k / (k + mean_count), years)
    totals = np.zeros(years)
    in_tail = rng.random(counts.sum()) > p["tail_quantile"]
    severities = np.where(in_tail,
                          p["tail_threshold"] + tail_factor * stats.genpareto.rvs(p["gpd_shape"], 0, p["gpd_scale"], size=counts.sum(), random_state=rng),
                          rng.choice(body, counts.sum()))
    np.add.at(totals, np.repeat(np.arange(years), counts), severities)
    return totals


def risk_measures(totals: np.ndarray) -> dict:
    var_995 = np.quantile(totals, 0.995)
    return {"Expected": totals.mean() / 1e6, "1-in-20 year": np.quantile(totals, 0.95) / 1e6,
            "1-in-200 year (VaR 99.5%)": var_995 / 1e6, "TVaR 99.5%": totals[totals >= var_995].mean() / 1e6}


# ---------- Hot periods (Model 2b outputs, aggregated for display) ----------
@st.cache_data(show_spinner=False)
def national_heat() -> pd.DataFrame:
    daily = art.table("hawkes_daily")
    national = daily.groupby("date")[["expected_hawkes", "expected_seasonal", "observed", "observed_destructive"]].sum()
    national["heat"] = national["expected_hawkes"] / national["expected_seasonal"]
    return national


@st.cache_data(show_spinner=False)
def hot_periods(quantile: float = 0.8, min_days: int = 3) -> pd.DataFrame:
    """Descriptive: runs of days where national heat is in the top 20% of the test period. Not causal."""
    national = national_heat()
    threshold = national["heat"].quantile(quantile)
    hot = national["heat"] >= threshold
    run_id = (hot != hot.shift()).cumsum()
    rows = []
    for _, run in national[hot].groupby(run_id[hot]):
        if len(run) >= min_days:
            rows.append({"start": run.index.min(), "end": run.index.max(), "days": len(run),
                         "peak heat": run["heat"].max(), "protests": int(run["observed"].sum()),
                         "destructive": int(run["observed_destructive"].sum())})
    return pd.DataFrame(rows), threshold
