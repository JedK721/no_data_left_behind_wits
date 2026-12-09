"""Tab 3: Capital at risk (notebook Model 1b). The distribution of yearly insured loss from 20,000 simulated years, with
the 1-in-200 year marked: how much money Sasria should keep ready. The simulation is the notebook's own (same seed and
parameters; tools/check_whatif.py confirms it reproduces the notebook's numbers exactly)."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import models
from lib.theme import INK, NB_GREEN, REFERENCE_GREY, SASRIA_GOLD, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Capital at risk", "How much money Sasria should keep ready for campus protest damage next year")
art.contract_warning()
info = art.manifest()

if not (art.has("actuarial_params.json") and art.has("actuarial_body_losses.npy")):
    art.pending("Capital at risk", "Model 1b parameters (actuarial_params, actuarial_body_losses)")
    footer(info["disclaimer"])
    st.stop()

params = art.json_file("actuarial_params")
SCENARIOS = {"Main estimate (with real-data credibility)": (1.0, params["credibility_z"]),
             "Claims data only (no real-episode weighting)": (1.0, 0.0),
             "If every grievance is mediated": (params["mediation_multiplier"], params["credibility_z"])}
choice = st.segmented_control("Scenario", list(SCENARIOS), default=list(SCENARIOS)[0], key="capital_scenario") or list(SCENARIOS)[0]
frequency, credibility = SCENARIOS[choice]
totals = models.simulate_losses(frequency, credibility, int(params["simulated_years"])) / 1e6
measures = models.risk_measures(totals * 1e6)
expected, one_in_20, one_in_200, tvar = (measures["Expected"], measures["1-in-20 year"], measures["1-in-200 year (VaR 99.5%)"],
                                         measures["TVaR 99.5%"])

kpi_row([
    kpi_card("A normal year", f"R{expected:,.0f}m", "expected insured loss", help="The average of 20,000 simulated years (Model 1b)."),
    kpi_card("A bad year (1 in 20)", f"R{one_in_20:,.0f}m", "exceeded one year in 20", help="95th percentile of the simulated years."),
    kpi_card("Capital to hold (1 in 200)", f"R{one_in_200:,.0f}m", "exceeded one year in 200",
             help="99.5th percentile: the 1-in-200-year level insurance solvency rules use to set capital."),
    kpi_card("If it is worse than that", f"R{tvar:,.0f}m", "average of the worst 1 in 200 years", help="Tail value at risk (TVaR 99.5%)."),
])

# ---------- present capital as a range (the notebook's Model 1e advice) ----------
if art.has("actuarial_sensitivity"):
    sens = art.table("actuarial_sensitivity")
    var_col = next(c for c in sens.columns if c.startswith("1-in-200"))
    low_cap, high_cap = sens[var_col].min(), sens[var_col].max()
    above = None
    if art.has("actuarial_backtest"):
        bt = art.table("actuarial_backtest")
        if {"observed loss (R m)", "predicted mean (R m)"} <= set(bt.columns):
            above = (bt["observed loss (R m)"] / bt["predicted mean (R m)"]).mean() - 1
    st.markdown(f'<div class="card flag"><div class="body"><b>Hold capital for a 1-in-200 year of R{low_cap / 1000:,.1f}bn to '
                f'R{high_cap / 1000:,.1f}bn, not one number.</b></div><div class="meta">The bad year depends on how much weight the few real '
                f'large damage episodes get (Model 1e). Tested on 2024 and 2025, years the model never saw: both landed inside its range'
                + (f", but actual losses ran about {above:.0%} above its central prediction" if above is not None and above > 0 else "")
                + ". Re-check it every year as new claims come in.</div></div>", unsafe_allow_html=True)

with st.container(border=True, key="panel_capital"):
    panel_heading(":material/stacked_bar_chart:", "20,000 possible next years",
                  "Each bar: how many simulated years had a total insured loss in that range. The red line is the capital to hold.")
    edges = np.linspace(0, np.quantile(totals, 0.9995), 80)
    counts, edges = np.histogram(np.clip(totals, 0, edges[-1]), bins=edges)
    mids = (edges[:-1] + edges[1:]) / 2
    colours = [SERIES_RED if m >= one_in_200 else SASRIA_GOLD if m >= one_in_20 else "#BFD6C9" for m in mids]
    fig = go.Figure(go.Bar(x=mids, y=counts, width=np.diff(edges), marker_color=colours, marker_line_width=0,
                           hovertemplate="R%{x:,.0f}m: %{y:,} of 20,000 years<extra></extra>"))
    for value, label, colour, dash in [(expected, "normal year", NB_GREEN, "dot"), (one_in_20, "1 in 20", SASRIA_GOLD, "dash"),
                                        (one_in_200, "1 in 200: capital to hold", SERIES_RED, "solid")]:
        fig.add_vline(x=value, line_color=colour, line_dash=dash, line_width=2.2 if dash == "solid" else 1.6)
        fig.add_annotation(x=value, y=1.0, yref="paper", text=f"<b>{label}</b><br>R{value:,.0f}m", showarrow=False,
                           xanchor="left", xshift=4, yshift=-6, align="left", font=dict(color=INK, size=12), bgcolor="rgba(255,255,255,0.85)")
    fig.update_layout(height=430, margin=dict(t=20, b=10), bargap=0, showlegend=False,
                      xaxis=dict(title="total insured loss in a year (R million, 2025 rand)", tickformat=",.0f"),
                      yaxis=dict(title="simulated years"))
    st.plotly_chart(fig, config={"displayModeBar": False})
    st.caption("Model 1b: how many claims a year (negative binomial) × how large each is, with an extreme-value tail for the "
               "largest losses, weighted towards real damage episodes (credibility). Gold: worse than 1 in 20; red: worse than 1 in 200.")

left, right = st.columns(2, gap="medium")
with left, st.container(border=True, key="panel_scenarios"):
    panel_heading(":material/compare_arrows:", "The three estimates side by side", "From the notebook's own risk table (R million a year).")
    if art.has("actuarial_risk"):
        risk = art.table("actuarial_risk").rename(columns={"index": "estimate"})
        risk["estimate"] = risk["estimate"].replace({"Synthetic data only": "Claims data only",
                                                     "With real-data credibility (main)": "Main estimate (real episodes weighted in)",
                                                     "Credibility + mediate every grievance": "Main estimate, every grievance mediated"})
        st.dataframe(risk.round(0), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(c.replace(" (R m)", ""), format="R%.0fm")
                                    for c in risk.columns if c.endswith("(R m)")})
    st.caption("The real-data weighting raises the bad-year figures: the claims data has fewer very large losses than real "
               "episodes such as UFH 2025 (see Findings → Damage and recovery).")
with right, st.container(border=True, key="panel_backtest"):
    panel_heading(":material/fact_check:", "Does it hold up?", "Model 1e: the loss model refitted without the last years, "
                  "then checked against them.")
    if art.has("actuarial_backtest"):
        backtest = art.table("actuarial_backtest")
        keep = [c for c in ["year", "observed loss (R m)", "predicted mean (R m)", "loss 90% range (R m)", "inside 90% range",
                            "observed claims", "claims 90% range"] if c in backtest.columns]
        st.dataframe(backtest[keep].round(0), hide_index=True, width="stretch",
                     column_config={"observed loss (R m)": st.column_config.NumberColumn("actual loss", format="R%.0fm"),
                                    "predicted mean (R m)": st.column_config.NumberColumn("predicted", format="R%.0fm"),
                                    "loss 90% range (R m)": "predicted range (R m, 90%)", "inside 90% range": "loss inside range?",
                                    "observed claims": "actual claims", "claims 90% range": "predicted claims range"})
        st.caption("The yearly loss for both years landed inside the model's range. 2025 had more claims than the model expected, "
                   "so if claim numbers keep rising, the bad-year figure could be on the low side.")
    else:
        st.caption("Backtest table not exported yet.")
footer(info["disclaimer"])
