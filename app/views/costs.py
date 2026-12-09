"""Module 5 (submission): Awareness, "What a protest costs you". Converts one destructive protest into rand, teaching days
and students affected, and shows the student awareness gap. Sources: Model 1a (cost per destructive protest, 2025 rand),
the notebook's per-university impact table, notebook Figures 11 and 12. Unit costs for bursaries or beds are not in the
notebook, so they are entered by the user with their source."""
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib.theme import SERIES_GOLD, SERIES_GREEN, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("What a protest costs", "One protest that turns destructive, in rand, teaching days and students: a calculator for awareness campaigns")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})
unis = art.table("universities").set_index("university_id") if art.has("universities") else None

with st.container(border=True, key="panel_calculator"):
    panel_heading(":material/calculate:", "The cost of one destructive protest",
                  "Pick a university. Numbers are averages from the data: what a typical destructive protest there has cost.")
    c = st.columns([1.4, 1, 1], vertical_alignment="bottom")
    choices = sorted(unis.index) if unis is not None else []
    uni = c[0].selectbox("University", choices, index=choices.index("WITS") if "WITS" in choices else 0,
                         format_func=lambda u: f"{u} · {unis.loc[u, 'name']}" if unis is not None else u)
    count = c[1].number_input("Destructive protests", min_value=1, max_value=20, value=1, step=1)
    unit_cost = c[2].number_input("Optional: cost of one bursary (R)", min_value=0, value=0, step=1000,
                                  help="The notebook has no bursary cost. Enter a figure with its source (for example an NSFAS "
                                       "average) to convert the loss into bursaries. Left at 0, the conversion is hidden.")

    impact = None
    if art.has("university_impact"):
        table = art.table("university_impact")
        table = table.set_index("university_id") if "university_id" in table.columns else table
        impact = table.loc[uni] if uni in table.index else None
    national = art.table("academic_impact").set_index(art.table("academic_impact").columns[0]) if art.has("academic_impact") else None

    loss = h.get("cost_per_destructive_protest_r")
    cards = []
    if loss:
        cards.append(kpi_card("Insured loss", f"R{loss * count / 1e6:,.1f}m", "2025 rand, national average per protest",
                              help="Model 1a: average insured loss of a protest that turns destructive, in 2025 rand."))
    if impact is not None:
        cards.append(kpi_card("Teaching days lost", f"{impact['teaching_days_lost'] * count:,.1f}", f"at {uni}, on average",
                              help="Average teaching days lost per destructive protest at this university (notebook impact table)."))
        cards.append(kpi_card("Students affected", f"{impact['students_affected'] * count:,.0f}", "on average",
                              help="Average number of students affected per destructive protest at this university."))
        cards.append(kpi_card("Days until recovered", f"{impact['recovery_days']:,.0f}", f"teaching moved online {impact['online_fallback']:.0%} of the time",
                              help="Average days until the campus recovered after a destructive protest at this university."))
    if unit_cost and loss:
        cards.append(kpi_card("Equal to", f"{loss * count / unit_cost:,.0f} bursaries", f"at R{unit_cost:,.0f} each (your figure)",
                              help="Insured loss divided by the bursary cost you entered. State its source when you present it."))
    if cards:
        kpi_row(cards)
    else:
        art.pending("Cost calculator", "university_impact and Model 1a cost (EXPORT cell)")
    if impact is not None:
        st.caption(f"Student-days of teaching lost: about {impact['students_affected'] * impact['teaching_days_lost'] * count:,.0f} "
                   f"(students affected × teaching days lost). The insured loss is only part of the bill: universities carry the "
                   "uninsured share themselves (see Data story, Figure 6).")

left, right = st.columns(2, gap="medium")
with left, st.container(border=True, key="panel_awareness"):
    panel_heading(":material/psychology_alt:", "The awareness gap", "Share of surveyed students who know each of these (notebook Figure 12).")
    if art.has("fig15_awareness"):
        aware = art.table("fig15_awareness").sort_values("percent")
        fig = go.Figure(go.Bar(x=aware["percent"], y=aware["measure"], orientation="h", marker_color=SERIES_GOLD,
                               text=[f"{v:.0f}%" for v in aware["percent"]], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
        fig.update_layout(height=320, margin=dict(l=10, r=40, t=10, b=10), xaxis=dict(range=[0, 100], title="% of students"))
        st.plotly_chart(fig, config={"displayModeBar": False})
    else:
        art.pending("Awareness gap", "Figure 12 table (EXPORT cell, impact_tables)")

with right, st.container(border=True, key="panel_campaign"):
    panel_heading(":material/campaign:", "Campaigns close the gap",
                  "Students who attended an awareness campaign, compared with those who did not (notebook Figure 12).")
    if art.has("fig15_campaign"):
        camp = art.table("fig15_campaign")
        key = camp.columns[0]
        camp = camp.set_index(key)
        measures = [m for m in ["aware_sasria", "fin_impact", "dialogue_willing"] if m in camp.columns]
        names = {"aware_sasria": "Aware of Sasria", "fin_impact": "Aware of the financial impact", "dialogue_willing": "Willing to talk"}
        fig = go.Figure()
        for attended, colour, label in [(False, "#BDBDB6", "did not attend"), (True, SERIES_GREEN, "attended a campaign")]:
            row = camp.loc[attended] if attended in camp.index else camp.loc[str(attended)] if str(attended) in camp.index else None
            if row is not None:
                fig.add_trace(go.Bar(x=[names[m] for m in measures], y=[row[m] for m in measures], name=label, marker_color=colour,
                                     text=[f"{row[m]:.0f}%" for m in measures], textposition="outside", cliponaxis=False))
        fig.update_layout(barmode="group", height=320, margin=dict(t=10, b=10), yaxis=dict(range=[0, 100], title="% of students"),
                          legend=dict(y=-0.2))
        st.plotly_chart(fig, config={"displayModeBar": False})
        st.caption("Peer-led awareness works: the submission's awareness plan builds on this, informing rather than lecturing.")
    else:
        art.pending("Campaign effect", "Figure 12 table (EXPORT cell, impact_tables)")
footer(info["disclaimer"])
