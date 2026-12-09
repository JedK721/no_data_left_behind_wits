"""Tab 4: Pricing for Sasria (notebook Model 1d). Each university's protest-risk price now, and if it engaged every
grievance before a protest: the pricing action for Sasria (a premium credit that rewards early engagement)."""
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib.theme import REFERENCE_GREY, SERIES_GREEN, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Pricing for Sasria", "Each university's protest-risk price today, and with early engagement: the case for a premium credit")
art.contract_warning()
info = art.manifest()

if not art.has("risk_price_engagement"):
    art.pending("Pricing", "comparison (Model 1d, part 2)")
    footer(info["disclaimer"])
    st.stop()

table = art.table("risk_price_engagement")
now, later = "price now (R m)", "price if engaging (R m)"
unis = art.table("universities").set_index("university_id") if art.has("universities") else None
total_now, total_later = table[now].sum(), table[later].sum()

kpi_row([
    kpi_card("Price of protest risk today", f"R{total_now:,.0f}m a year", "all 26 universities",
             help="Model 1d: next year's expected loss plus a charge for holding capital against a bad year, per university."),
    kpi_card("With early engagement", f"R{total_later:,.0f}m a year", f"saving R{total_now - total_later:,.0f}m",
             help="The same price if every grievance were engaged before a protest (Model 1d, part 2)."),
    kpi_card("Typical discount", f"{table['price cut'].median():.0%}", "off a university's price",
             help="Median price cut across universities: the basis for a premium credit."),
    kpi_card("Biggest saving", f"{table.sort_values('saving (R m)').iloc[-1]['university_id']}",
             f"R{table['saving (R m)'].max():,.0f}m a year", help="The university whose price would fall the most."),
])

with st.container(border=True, key="panel_pricing"):
    panel_heading(":material/sell:", "Price now vs with early engagement, by university",
                  "Red dot: price today. Green dot: price if the university engaged every grievance before a protest. "
                  "Sorted by price today.")
    ordered = table.sort_values(now)
    names = [f"{u} · {unis.loc[u, 'name']}" if unis is not None and u in unis.index else u for u in ordered["university_id"]]
    fig = go.Figure()
    for y, a, b in zip(names, ordered[now], ordered[later]):
        fig.add_trace(go.Scatter(x=[b, a], y=[y, y], mode="lines", line=dict(color=REFERENCE_GREY, width=2), hoverinfo="skip",
                                 showlegend=False))
    fig.add_trace(go.Scatter(x=ordered[now], y=names, mode="markers", name="price today", marker=dict(color=SERIES_RED, size=11),
                             customdata=ordered[["saving (R m)", "price cut"]],
                             hovertemplate="%{y}<br>today: R%{x:,.1f}m<br>saving R%{customdata[0]:,.1f}m (%{customdata[1]:.0%})<extra></extra>"))
    fig.add_trace(go.Scatter(x=ordered[later], y=names, mode="markers", name="with early engagement", marker=dict(color=SERIES_GREEN, size=11),
                             hovertemplate="%{y}<br>with engagement: R%{x:,.1f}m<extra></extra>"))
    fig.update_layout(height=max(520, 24 * len(ordered) + 80), margin=dict(l=10, r=20, t=10, b=10),
                      xaxis=dict(title="protest-risk price (R million a year, 2025 rand)", tickformat=",.0f"), legend=dict(y=-0.08))
    st.plotly_chart(fig, config={"displayModeBar": False})

left, right = st.columns([1.1, 1], gap="medium")
with left, st.container(border=True, key="panel_action"):
    panel_heading(":material/handshake:", "The pricing action for Sasria")
    st.markdown(f"""
- **Offer a premium credit for early engagement.** Engaging every grievance before a protest would cut a typical university's
  price by about **{table['price cut'].median():.0%}**, R{total_now - total_later:,.0f}m a year across the system.
- **Ask for evidence, not promises:** grievance logs showing acknowledgement and dialogue before protests, the conditions
  Model 3b links to lower damage.
- **Start where the money is:** the five universities with the biggest savings account for
  R{table.sort_values('saving (R m)', ascending=False).head(5)['saving (R m)'].sum():,.0f}m of it.
""")
    st.caption("Indicative only, not a Sasria tariff. Based on an association in the data (engaged protests turned destructive less "
               "often), not a proven cause.")
with right, st.container(border=True, key="panel_price_table"):
    panel_heading(":material/table:", "Every university")
    st.dataframe(table, hide_index=True, width="stretch", height=330, column_config={
        "university_id": st.column_config.TextColumn("University"),
        "engages now": st.column_config.NumberColumn("Engages today", format="percent"),
        now: st.column_config.NumberColumn("Price today", format="R%.1fm"),
        later: st.column_config.NumberColumn("With engagement", format="R%.1fm"),
        "saving (R m)": st.column_config.NumberColumn("Saving", format="R%.1fm"),
        "price cut": st.column_config.NumberColumn("Discount", format="percent")})
footer(info["disclaimer"])
