"""What if? Push sliders and watch the notebook's own fitted models respond (Model 3b, Model 1a, Model 1b)."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import models
from lib.theme import (NB_GREEN, REFERENCE_GREY, SERIES_GOLD, SERIES_GREEN, SERIES_RED, footer, kpi, page_header)

page_header("What if?", "Change what universities, students and Sasria do, and see the effect on damage and money")
art.contract_warning()
info = art.manifest()
st.info("These are the notebook's fitted models re-run on your settings. They describe **associations in the data**: "
        "read them as the size of the prize, not a guarantee. Sliders stay inside the range the models were trained on.", icon="ℹ️")

tab_escalation, tab_actions, tab_losses = st.tabs(["① Will a protest turn destructive?", "② Act before the protest",
                                                   "③ What it costs Sasria"])

# ---------------- Model 3b ----------------
with tab_escalation:
    if not art.has("escalation_driver_model.joblib", "escalation_whatif_base"):
        art.pending("Escalation what-if", "Model 3b driver model")
    else:
        unis = ["All universities"] + sorted(art.table("escalation_whatif_base")["university_id"].unique())
        controls, result = st.columns([1, 1.5], gap="large")
        with controls:
            uni = st.selectbox("Protests at", unis, key="esc_uni")
            uni_id = None if uni == "All universities" else uni
            recorded = models.recorded_engagement_share(uni_id)
            engaged = st.slider("Grievances engaged before the protest", 0, 100, int(round(recorded * 100)), format="%d%%",
                                help=f"As recorded: {recorded:.0%}")
            reports = st.slider("Change in earlier reports of the same grievance", -2, 3, 0,
                                help="Negative = grievances resolved before they are reported again")
            delay = st.slider("Change in average funding delay (days)", -14, 14, 0, step=1)
            excluded = st.slider("Change in financially excluded students", -200, 200, 0, step=10)
            season = st.radio("Timing", ["As recorded", "All in registration season (Jan–Apr)", "None in registration season"], horizontal=False)
            size = st.select_slider("Protest size (students affected)", options=[0.5, 0.75, 1.0, 1.5, 2.0], value=1.0,
                                    format_func=lambda v: f"×{v:g}")
        edits = {"add": {"grievance_previous_reports": reports, "average_funding_delay_days": delay,
                         "financially_excluded_students": excluded},
                 "season": {"As recorded": None, "All in registration season (Jan–Apr)": "all", "None in registration season": "none"}[season],
                 "size_factor": size,
                 "engaged_share": None if engaged == int(round(recorded * 100)) else engaged / 100}
        with st.spinner("Re-scoring protests with the Model 3b logistic model…"):
            baseline, edited, n = models.escalation_risk(edits, uni_id)
        with result:
            k = st.columns(3)
            kpi(k[0], "As recorded", f"{baseline:.1%}", f"chance a protest turns destructive · {n:,} unseen protests")
            kpi(k[1], "With your changes", f"{edited:.1%}", "same protests, same model")
            delta = 100 * (edited - baseline)
            kpi(k[2], "Change", f"{delta:+.1f} pts", "percentage points")
            fig = go.Figure(go.Bar(x=["As recorded", "With your changes"], y=[baseline * 100, edited * 100],
                                   marker_color=[REFERENCE_GREY, SERIES_GREEN if edited <= baseline else SERIES_RED],
                                   text=[f"{baseline:.1%}", f"{edited:.1%}"], textposition="outside", width=0.5))
            fig.update_layout(height=300, yaxis_title="% of protests destructive", yaxis_range=[0, max(baseline, edited) * 130],
                              title="Predicted share of protests that turn destructive")
            st.plotly_chart(fig, config={"displayModeBar": False})
            if art.has("escalation_drivers"):
                drivers = art.table("escalation_drivers").rename(columns={"index": "driver"})
                drivers = drivers.sort_values("change in destructive risk (percentage points)")
                value = drivers["change in destructive risk (percentage points)"]
                colours = [SERIES_RED if lo > 0 else SERIES_GREEN if hi < 0 else REFERENCE_GREY for lo, hi in zip(drivers["95% low"], drivers["95% high"])]
                fig = go.Figure(go.Scatter(x=value, y=drivers["driver"], mode="markers", marker=dict(color=colours, size=10),
                                           error_x=dict(type="data", symmetric=False, array=drivers["95% high"] - value,
                                                        arrayminus=value - drivers["95% low"], color="#B9B6AC")))
                fig.add_vline(x=0, line_color="#000000", line_width=1)
                fig.update_layout(height=330, title="Reference: each change on its own (Model 3b, 95% bootstrap interval)",
                                  xaxis_title="change in chance of a destructive protest (percentage points)", margin=dict(l=10))
                st.plotly_chart(fig, config={"displayModeBar": False})
                st.caption("Red raises risk, green lowers it, grey = no clear effect. Escalation is only modestly predictable "
                           f"(AUC {art.headline('escalation_auc', float('nan')):.2f}), so use this to prioritise, not to label campuses.")

# ---------------- Model 1a ----------------
with tab_actions:
    if not art.has("bn_damage_values.npy", "bn_meta.json", "bn_population"):
        art.pending("Stakeholder actions", "Model 1a Bayesian network tables")
    else:
        meta = art.json_file("bn_meta")
        actions = meta["node_states"]["Action before protest"]
        controls, result = st.columns([1, 1.5], gap="large")
        with controls:
            policy = st.radio("Before each protest, stakeholders…", ["Do what they did (status quo)"] + actions, index=4 if len(actions) >= 4 else 0)
            coverage = st.slider("…for this share of grievances", 0, 100, 100, format="%d%%",
                                 help="The rest keep the status-quo mix of actions", disabled=policy.startswith("Do what"))
            short_delays = st.toggle("Funding delays cut to 'Short' everywhere")
            no_repeats = st.toggle("Repeat grievances resolved (all 'New')")
        conditions = {}
        if short_delays:
            conditions["Funding delay"] = "Short"
        if no_repeats:
            conditions["Repeat grievance"] = "New"
        status_quo = models.bn_damage_mix(set_conditions=conditions or None)
        if policy.startswith("Do what"):
            mix = status_quo
        else:
            mix = coverage / 100 * models.bn_damage_mix({policy: 1.0}, conditions or None) + (1 - coverage / 100) * status_quo
        summary = models.bn_summary(mix)
        st.session_state["bn_ratio"] = summary["P(destructive)"] / summary["status quo P(destructive)"]
        with result:
            k = st.columns(3)
            kpi(k[0], "Protests destructive", f"{summary['P(destructive)']:.1%}", f"status quo {summary['status quo P(destructive)']:.1%}")
            kpi(k[1], "Severe damage", f"{summary['P(severe)']:.1%}", "share of all protests")
            saving = summary["national saving per year (R m)"]
            kpi(k[2], "National saving / year", f"R{saving:,.0f}m" if saving >= 0 else f"−R{-saving:,.0f}m",
                f"{meta['protests_per_year']:,.0f} protests a year")
            levels = meta["node_states"]["Damage"]
            base_mix = models.bn_damage_mix()
            fig = go.Figure()
            fig.add_trace(go.Bar(x=levels, y=base_mix * 100, name="Status quo", marker_color=REFERENCE_GREY))
            fig.add_trace(go.Bar(x=levels, y=mix * 100, name="Your scenario", marker_color=NB_GREEN))
            fig.update_layout(barmode="group", height=320, yaxis_title="% of protests", title="Damage level of protests",
                              bargap=0.3, bargroupgap=0.08)
            st.plotly_chart(fig, config={"displayModeBar": False})
            if short_delays and no_repeats and policy == "Mediation":
                st.warning(f"Upper bound: only {meta['combined_support']} training protests had mediation, short delays and no repeats together.")
            st.caption("Model 1a Bayesian network (fitted 2011–2023). Choosing an action uses do(): it cuts the arrows into the action, "
                       "so you see the action's effect, not which grievances tend to receive it. SRC involvement shows only a small association.")

# ---------------- Model 1b ----------------
with tab_losses:
    if not art.has("actuarial_params.json", "actuarial_body_losses.npy"):
        art.pending("Loss model", "Model 1b parameters")
    else:
        params = art.json_file("actuarial_params")
        controls, result = st.columns([1, 1.5], gap="large")
        with controls:
            link = st.toggle("Use the scenario from tab ②", value=False,
                             help="Scales claim frequency by tab ②'s drop in destructive protests, as Model 1b does for mediation")
            if link:
                ratio = float(st.session_state.get("bn_ratio", 1.0))
                st.metric("Claim frequency from tab ②", f"×{ratio:.2f}")
            else:
                ratio = 1 - st.slider("Cut in destructive protests (claims)", 0, 60, 0, format="%d%%") / 100
            z = st.slider("Weight given to real reported large episodes, Z", 0, 50, int(round(params["credibility_z"] * 100)),
                          format="%d%%", help=f"Bühlmann credibility estimate: {params['credibility_z']:.0%}. Higher Z = fatter tail.")
            years = st.select_slider("Simulated years", [5_000, 10_000, 20_000], value=10_000)
        with st.spinner("Simulating years of claims (Model 1b Monte Carlo)…"):
            base_totals = models.simulate_losses(1.0, params["credibility_z"], years)
            totals = models.simulate_losses(ratio, z / 100, years)
        base_risk, risk = models.risk_measures(base_totals), models.risk_measures(totals)
        with result:
            k = st.columns(3)
            for column, key in zip(k, ["Expected", "1-in-200 year (VaR 99.5%)", "TVaR 99.5%"]):
                diff = risk[key] - base_risk[key]
                kpi(column, key, f"R{risk[key]:,.0f}m", f"{'+' if diff >= 0 else '−'}R{abs(diff):,.0f}m vs main estimate")
            fig = go.Figure()
            fig.add_trace(go.Histogram(x=base_totals / 1e6, name="Main estimate (Model 1b)", marker_color=REFERENCE_GREY, opacity=0.55, nbinsx=90))
            fig.add_trace(go.Histogram(x=totals / 1e6, name="Your scenario", marker_color=NB_GREEN, opacity=0.65, nbinsx=90))
            fig.add_vline(x=risk["1-in-200 year (VaR 99.5%)"], line_color=SERIES_GOLD, line_dash="dash",
                          annotation_text="1-in-200 year", annotation_position="top")
            fig.update_layout(barmode="overlay", height=330, xaxis_title="Total insured loss in a year (R million, 2025 rand)",
                              yaxis_title="simulated years", title="Distribution of yearly insured loss")
            st.plotly_chart(fig, config={"displayModeBar": False})
            st.caption(f"Negative binomial claim counts (next-year level {params['recent_level']:.0f} claims) × claim sizes from the data "
                       f"with an extreme-value tail above R{params['tail_threshold'] / 1e6:.1f}m. The claims data under-represents catastrophic "
                       f"losses; Z blends in the {params['n_real_large']} real large episodes.")

footer(info["disclaimer"])
