"""Module 1 (submission): Damage and escalation analysis. Which pre-protest conditions separate peaceful protests from
damaging ones. Sources: MODEL 2A/2B (fitted on 2011-2023, checked on unseen protests), notebook Figures 11 and 12."""
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import figures
from lib.theme import INK, REFERENCE_GREY, SERIES_GREEN, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Why protests turn destructive", "Most protests stay peaceful. These are the conditions that separate the ones that cause damage")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})

cards = []
if "destructive_base_rate" in h:
    cards.append(kpi_card("Protests that turn destructive", f"{h['destructive_base_rate']:.0%}", "about 1 in 5",
                          help="Share of protests in the data that caused property damage."))
if "engagement_effect_pp" in h:
    cards.append(kpi_card("Engaging students first", f"{h['engagement_effect_pp']:+.1f} points", "change in the chance of damage",
                          help="MODEL 2B: management engaging students before the protest, compared with not, on protests the model never saw."))
if "escalation_auc" in h:
    cards.append(kpi_card("Can we tell in advance?", f"{round(100 * h['escalation_auc'])} in 100", "right, where guessing gets 50",
                          help=f"MODEL 2A: shown one protest that turned destructive and one that didn't, the model ranks the right one "
                               f"riskier {round(100 * h['escalation_auc'])} times in 100 (AUC {h['escalation_auc']:.3f}). Useful for priorities, "
                               "not for labelling one protest."))
if cards:
    kpi_row(cards)

left, right = st.columns([1.25, 1], gap="medium")
with left, st.container(border=True, key="panel_drivers"):
    panel_heading(":material/balance:", "What raises or lowers the chance of damage",
                  "Each bar: how much one change would move the chance that a protest turns destructive, everything else equal.")
    if art.has("escalation_drivers"):
        drivers = art.table("escalation_drivers").set_index("index").iloc[::-1]
        effect = drivers["change in destructive risk (percentage points)"]
        clear = drivers["clear effect?"] == "yes"
        colours = [SERIES_GREEN if v < 0 and c else SERIES_RED if c else REFERENCE_GREY for v, c in zip(effect, clear)]
        fig = go.Figure(go.Bar(x=effect, y=drivers.index, orientation="h", marker_color=colours,
                               error_x=dict(type="data", symmetric=False, array=drivers["95% high"] - effect,
                                            arrayminus=effect - drivers["95% low"], color="#6E6E69"),
                               text=[f"{v:+.1f}" for v in effect], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>%{x:+.1f} percentage points<extra></extra>"))
        fig.add_vline(x=0, line_color=INK, line_width=1)
        fig.update_layout(height=380, margin=dict(l=10, r=40, t=10, b=10), xaxis_title="change in the chance of damage (percentage points)")
        st.plotly_chart(fig, config={"displayModeBar": False})
        st.caption("Green lowers the risk, red raises it, grey: no clear effect (the 95% range crosses zero). From MODEL 2B, "
                   "an association in the data rather than proof of cause.")
    else:
        art.pending("Escalation drivers", "MODEL 2B")

with right, st.container(border=True, key="panel_dialogue"):
    panel_heading(":material/forum:", "Talking early works",
                  "Share of protests that caused damage, with and without dialogue (all protests in the data).")
    if art.has("fig12_engagement_damage"):
        table = art.table("fig12_engagement_damage")
        fig = go.Figure()
        for held, colour in [("No", SERIES_RED), ("Yes", SERIES_GREEN)]:
            part = table[table["held"] == held]
            fig.add_trace(go.Bar(x=part["action"], y=part["damage_rate"], name=f"{'with' if held == 'Yes' else 'without'}",
                                 marker_color=colour, text=[f"{v:.0%}" for v in part["damage_rate"]], textposition="outside",
                                 cliponaxis=False, hovertemplate="%{x}<br>" + held + ": %{y:.1%} caused damage<extra></extra>"))
        fig.update_layout(barmode="group", height=330, margin=dict(t=10, b=10), yaxis_tickformat=".0%",
                          yaxis_title="protests that caused damage", legend=dict(y=-0.18))
        st.plotly_chart(fig, config={"displayModeBar": False})
        before = table[(table["action"].str.startswith("Engagement"))].set_index("held")["damage_rate"]
        st.caption(f"Engaging before a protest: {before['No']:.0%} caused damage without it, {before['Yes']:.0%} with it. "
                   "Mediation happens during the protest, so read it as de-escalation, not prevention (notebook Figure 12).")
    else:
        art.pending("Dialogue and damage", "Figure 12 table (EXPORT cell, impact_tables)")

with st.container(border=True, key="panel_triggers"):
    panel_heading(":material/category:", "What the protest is about matters little",
                  "Share of protests that turned destructive, by the main grievance (notebook Figure 11).")
    if art.has("fig11_grievance_triggers"):
        triggers = art.table("fig11_grievance_triggers").sort_values("destr_pct")
        fig = go.Figure(go.Bar(x=triggers["destr_pct"] / 100, y=triggers["primary_grievance"], orientation="h", marker_color=SERIES_RED,
                               text=[f"{v:.0f}%" for v in triggers["destr_pct"]], textposition="outside", cliponaxis=False,
                               customdata=triggers["total"],
                               hovertemplate="%{y}: %{x:.1%} of %{customdata:,} protests turned destructive<extra></extra>"))
        fig.update_layout(height=300, margin=dict(l=10, r=40, t=10, b=10), xaxis=dict(tickformat=".0%", range=[0, 0.3],
                                                                                         title="share that turned destructive"))
        st.plotly_chart(fig, config={"displayModeBar": False})
        low, high = triggers["destr_pct"].min(), triggers["destr_pct"].max()
        st.caption(f"Every grievance type turns destructive between {low:.0f}% and {high:.0f}% of the time. How a grievance is handled "
                   "(above) matters more than what it is about.")
    elif (art.ARTIFACTS / "figures" / "fig11_grievance_vs_destructive.png").exists():
        st.image(str(art.ARTIFACTS / "figures" / "fig11_grievance_vs_destructive.png"), width="stretch")

for name in ["model2a_escalation_models", "model2b_escalation_drivers"]:
    figure = next((f for f in figures.MODEL_FIGURES if f.file == name), None)
    if figure and (art.ARTIFACTS / "figures" / f"{name}.png").exists():
        figures.show(figure)
footer(info["disclaimer"])
