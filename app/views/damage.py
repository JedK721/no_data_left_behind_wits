"""Modules 2 and 3 (submission): Asset priority ranking and recovery. What gets damaged most and costs most, how long
teaching takes to recover, and the real damage episodes. Sources: notebook Figures 13 and 14, academic impact table,
MODEL 5's real episodes."""
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib.theme import SASRIA_GOLD, SERIES_GOLD, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Damage and recovery", "Which assets to protect first, and how long teaching takes to recover when protest turns destructive")
art.contract_warning()
info = art.manifest()
TEACHING_CRITICAL = {"Buildings", "Equipment"}

# ---------- headline numbers ----------
cards = []
if art.has("fig13_assets"):
    assets = art.table("fig13_assets").rename(columns={"index": "asset"})
    asset_col = "damaged_asset_category" if "damaged_asset_category" in assets.columns else assets.columns[0]
    assets = assets.rename(columns={asset_col: "asset"})
    share = assets.loc[assets["asset"].isin(TEACHING_CRITICAL), "incident_count"].sum() / assets["incident_count"].sum()
    cards.append(kpi_card("Damage to teaching-critical assets", f"{share:.0%}", "academic buildings and teaching equipment",
                          help="Share of destructive protests whose main damage was to buildings or teaching/lab equipment (notebook Figure 13)."))
if art.has("fig14_recovery"):
    recovery = art.table("fig14_recovery").set_index("damage_severity_clean")
    if "Severe" in recovery.index:
        cards.append(kpi_card("Recovery after severe damage", f"{recovery.loc['Severe', 'mean_days']:.0f} days", "on average",
                              help="Mean days until the campus recovered, for protests with severe property damage (notebook Figure 14)."))
        cards.append(kpi_card("Teaching moved online", f"{recovery.loc['Severe', 'alt_learning_pct']:.0f}%", "of severe-damage cases",
                              help="Share of severe-damage cases where alternative or online learning was activated (notebook Figure 14)."))
if art.has("real_episodes"):
    episodes = art.table("real_episodes")
    cards.append(kpi_card("Real damage episodes on record", f"{len(episodes)}", f"R{episodes['damage (2025 R m)'].sum():,.0f}m in 2025 rand",
                          help="Real, publicly reported damage episodes the notebook uses to check its loss model (MODEL 5)."))
if cards:
    kpi_row(cards)

# ---------- module 2: asset priority ----------
with st.container(border=True, key="panel_assets"):
    panel_heading(":material/domain:", "Which assets to protect first",
                  "Destructive protests by the main asset damaged: how often, how costly, and the teaching days lost. "
                  "Gold: teaching-critical (academic buildings, teaching and lab equipment).")
    if art.has("fig13_assets"):
        ordered = assets.sort_values("incident_count")
        colours = [SERIES_GOLD if a in TEACHING_CRITICAL else "#BDBDB6" for a in ordered["asset"]]
        cost_col = "est_damage_sum_zar" if "est_damage_sum_zar" in ordered.columns else None
        hover = [f"<b>{r.asset}</b><br>{int(r.incident_count):,} destructive protests"
                 + (f"<br>R{getattr(r, cost_col) / 1e9:,.2f} billion estimated damage" if cost_col else "")
                 + f"<br>{r.avg_teaching_days_lost:.1f} teaching days lost on average" for r in ordered.itertuples()]
        fig = go.Figure(go.Bar(x=ordered["incident_count"], y=ordered["asset"], orientation="h", marker_color=colours,
                               text=[f"{int(v):,}" for v in ordered["incident_count"]], textposition="outside", cliponaxis=False,
                               hovertext=hover, hoverinfo="text"))
        fig.update_layout(height=300, margin=dict(l=10, r=40, t=10, b=10), xaxis_title="destructive protests")
        st.plotly_chart(fig, config={"displayModeBar": False})
        st.caption("All five asset types are damaged about equally often, so protecting teaching-critical assets is a choice about "
                   "what learning cannot do without, not about which is hit most. Notebook Figure 13; simulated data.")
    else:
        art.pending("Asset priority", "Figure 13 table (EXPORT cell, impact_tables)")

# ---------- module 3: recovery ----------
left, right = st.columns([1, 1.15], gap="medium")
with left, st.container(border=True, key="panel_recovery"):
    panel_heading(":material/schedule:", "How long recovery takes",
                  "Average days until the campus recovered, by how bad the damage was.")
    if art.has("fig14_recovery"):
        rec = recovery.reset_index()
        colours = [SERIES_RED if s == "Severe" else SASRIA_GOLD for s in rec["damage_severity_clean"]]
        fig = go.Figure(go.Bar(x=rec["damage_severity_clean"], y=rec["mean_days"], marker_color=colours,
                               text=[f"{d:.0f} days" for d in rec["mean_days"]], textposition="outside", cliponaxis=False,
                               customdata=rec[["median_days", "alt_learning_pct", "count"]],
                               hovertemplate="%{x} damage<br>%{y:.1f} days on average (median %{customdata[0]:.0f})"
                                             "<br>%{customdata[1]:.0f}% moved teaching online<br>%{customdata[2]:,} protests<extra></extra>"))
        fig.update_layout(height=300, margin=dict(t=10, b=10), yaxis_title="days to recover")
        st.plotly_chart(fig, config={"displayModeBar": False})
        ratio = rec.set_index("damage_severity_clean")["mean_days"]
        st.caption(f"Severe damage takes {ratio['Severe'] / ratio.drop('Severe').mean():.1f} times as long to recover from as minor or "
                   f"moderate damage. {rec['alt_learning_pct'].min():.0f}–{rec['alt_learning_pct'].max():.0f}% of damaged campuses switch to "
                   "online or alternative teaching. Notebook Figure 14; simulated data.")
    else:
        art.pending("Recovery", "Figure 14 table (EXPORT cell, impact_tables)")

with right, st.container(border=True, key="panel_cases"):
    panel_heading(":material/history_edu:", "Real cases",
                  "Publicly reported damage episodes, converted to 2025 rand. The last column: how often the simulated data "
                  "produces an episode at least this large.")
    if art.has("real_episodes"):
        table = episodes.rename(columns={"university": "university", "damage (2025 R m)": "damage (2025 R m)",
                                         "synthetic episodes this large": "simulated episodes this large"})
        st.dataframe(table[["university", "year", "damage (2025 R m)", "simulated episodes this large"]].round(1), hide_index=True)
        st.caption("Real episodes are far larger than almost anything in the simulated data (UFH 2025: none as large). That is why "
                   "MODEL 5 gives real episodes extra weight when it sizes a bad year.")
    else:
        art.pending("Real cases", "real_episodes (MODEL 5)")

if art.has("academic_impact"):
    with st.container(border=True, key="panel_learning"):
        panel_heading(":material/school:", "What destruction does to learning",
                      "Average per protest: destructive compared with non-destructive (notebook academic impact table).")
        impact = art.table("academic_impact").rename(columns={
            "destr_label": "protest", "academic_disruption_pct": "classes disrupted (%)", "teaching_days_lost": "teaching days lost",
            "lectures_cancelled": "lectures cancelled", "assessments_postponed": "assessments postponed",
            "students_affected": "students affected", "academic_recovery_cost": "academic recovery cost (R)",
            "recovery_duration_days": "days to recover"})
        st.dataframe(impact.round(1), hide_index=True)
        st.caption("Per protest, on average. Simulated data (notebook academic impact table).")
footer(info["disclaimer"])
