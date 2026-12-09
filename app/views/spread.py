"""Does protest spread? The honest contagion view: what Model 2 tested, what it found, and what we show instead."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import research
from lib import models
from lib.theme import (INK_MUTED, NB_GREEN, REFERENCE_GREY, SASRIA_GOLD, SERIES_GOLD, SERIES_GREEN, SERIES_RED, footer, kpi,
                       page_header)

page_header("Does protest spread from campus to campus?", "No. Protests rise and fall together across the country, in national hot periods")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})

research.show(key="panel_research_spread")

# ---------- verdict ----------
if "contagion_found" in h:
    found = h["contagion_found"]
    title = "Contagion: tested, and found" if found else "Contagion: tested, not found"
    body = ("Activity rises after protests more than before them, and the model fits better forwards in time than backwards."
            if found else
            f"If one protest set off others, activity would rise <i>after</i> protests more than <i>before</i> them. It doesn't: "
            f"around destructive protests the after/before ratio is <b>{h['after_before_destructive_same']:.2f}</b> (1.00 = identical). "
            f"And a model fitted with time running <b>backwards</b> explains the data as well as one running forwards "
            f"(fit gain over no clustering: backwards {h['backward_gain']:.0f}, forwards {h['forward_gain']:.0f}). "
            f"Protests cluster inside <b>national hot periods of about {h['hot_period_days']:.0f} days</b>: they share a cause "
            f"(registration season, funding delays), they don't cause each other.")
    st.markdown(f'<div class="verdict"><h3>{title}</h3>{body}</div>', unsafe_allow_html=True)
else:
    art.pending("Contagion verdict", "Model 2c (event study + time reversal)")

st.write("")
c = st.columns(4)
kpi(c[0], "Hot period length", f"{h.get('hot_period_days', float('nan')):.0f} days", f"half-life {h.get('hot_period_half_life', float('nan')):.1f} days (Model 2a)")
kpi(c[1], "After ÷ before a protest", f"{h.get('after_before_destructive_same', float('nan')):.2f}", "same university, destructive (2c). Contagion: well above 1")
if art.has("linkage_structures"):
    kpi(c[2], "Does distance matter?", "No", "nearby campuses are not more linked")
else:
    kpi(c[2], "Universities moving together", "Nationally", "big universities swing most with every wave (Model 2a)")
kpi(c[3], "Early warning AUC", f"{h.get('early_warning_auc', float('nan')):.3f}", f"vs {h.get('seasonal_auc', float('nan')):.3f} seasonal-only (Model 2b, unseen data)")

st.markdown("### 1 · The test: activity before vs after a protest")
if art.has("event_study_curves"):
    curves = art.table("event_study_curves").set_index("day_offset")
    cols = st.columns(2)
    for column, where in zip(cols, ["same university", "other universities"]):
        fig = go.Figure()
        fig.add_vrect(x0=-7, x1=-1, fillcolor="#F3F1EA", line_width=0, layer="below", annotation_text="week before",
                      annotation_position="top right", annotation_xanchor="right")
        fig.add_vrect(x0=1, x1=7, fillcolor="#F3F1EA", line_width=0, layer="below", annotation_text="week after",
                      annotation_position="top left", annotation_xanchor="left")
        fig.add_hline(y=1, line_color=REFERENCE_GREY, line_dash="dot")
        for kind, colour in [("destructive", SERIES_RED), ("non-destructive", SERIES_GREEN)]:
            series = curves[f"{kind} | {where}"].copy()
            series.loc[0] = np.nan                                   # centre day dominated by same-day protests
            fig.add_trace(go.Scatter(x=series.index, y=series, name=f"around a {kind} protest", line=dict(color=colour, width=2),
                                     hovertemplate="day %{x}: %{y:.2f}× normal<extra></extra>"))
        fig.update_layout(title=f"Protests at the {where}", height=330, yaxis_title="× that university's normal rate",
                          xaxis_title="days before (−) and after (+) a protest", hovermode="x unified")
        column.plotly_chart(fig, config={"displayModeBar": False})
    st.caption("Contagion would make the right half of each curve higher than the left. The curves are mirror images: "
               "protests sit inside hot periods rather than starting them. Training years only.")
    with st.expander("Numbers: event study and time-reversal test"):
        if art.has("event_study_table"):
            st.dataframe(art.table("event_study_table").round(3), hide_index=True)
        if art.has("time_reversal"):
            st.dataframe(art.table("time_reversal").round(3), hide_index=True)
            st.caption("Contagion would make the forward fit clearly better and forward effects clearly larger (p < 0.05).")
else:
    art.pending("Event study", "Model 2c")

if art.has("linkage_structures"):                     # the linkage test (an earlier notebook's Model 1E), shown only if exported
    st.markdown("### 2 · Is there an epicentre? Does distance, province or prestige carry protest?")
    left, right = st.columns([1.35, 1])
    with left:
        if art.has("linkage_structures"):
            links = art.table("linkage_structures").set_index("linkage structure")
            links = links.drop("National, same sensitivity everywhere", errors="ignore").sort_values("test gain vs national")
            colours = [NB_GREEN if "Size-aware national (main model)" == name else (SERIES_GOLD if g > 2 else REFERENCE_GREY)
                       for name, g in zip(links.index, links["test gain vs national"])]
            fig = go.Figure(go.Bar(x=links["test gain vs national"], y=links.index, orientation="h", marker_color=colours,
                                   text=[f"{v:+.1f}" for v in links["test gain vs national"]], textposition="outside",
                                   hovertemplate="%{y}<br>test gain %{x:.1f}<extra></extra>"))
            fig.update_layout(height=470, title="How much each linkage idea improves the forecast of unseen protests",
                              xaxis_title="test log-likelihood gain vs one national rate (higher = better)", margin=dict(l=10, r=40))
            st.plotly_chart(fig, config={"displayModeBar": False})
        else:
            art.pending("Linkage structures", "Model 2a")
    with right:
        st.markdown(f"""
    A Hawkes model *can* assign each protest a "parent", an epicentre. Before drawing that on a map we checked whether
    the parent links carry real information:

    - **Distance** (nearby campuses influence each other more): no improvement.
    - **Province**, **prestige tier**, **institution type**, **historically disadvantaged**: no improvement beyond noise.
    - **University size**: the only thing that matters. Big universities move most with every national wave
      (UNISA has the most protests and the most sensitivity).

    Since the parent links don't hold up (Model 2c) and geography adds nothing (Model 2a), an epicentre arrow would show
    something our own models rejected. **What we show instead**: how hot the country is (hot-period gauge), each
    university's next-day risk, and which universities swing most with national waves.
    """)

st.markdown("### 3 · What we show instead: national hot periods")
if art.has("hawkes_daily"):
    national = models.national_heat()
    waves, threshold = models.hot_periods()
    fig = go.Figure()
    fig.add_hrect(y0=threshold, y1=max(national["heat"].max(), threshold) * 1.02, fillcolor="#FFF3D1", line_width=0, layer="below")
    fig.add_hline(y=1, line_color=REFERENCE_GREY, line_dash="dot", annotation_text="seasonal normal", annotation_position="bottom right")
    fig.add_trace(go.Scatter(x=national.index, y=national["heat"], name="national heat", line=dict(color=NB_GREEN, width=1.8),
                             hovertemplate="%{x|%d %b %Y}: %{y:.2f}× normal<extra></extra>"))
    fig.add_annotation(x=national.index[5], y=threshold, text="hot period (top 20% of days)", showarrow=False, yshift=10,
                       xanchor="left", font=dict(color=INK_MUTED, size=11))
    fig.update_layout(height=300, title="National heat: Hawkes next-day forecast ÷ seasonal-only forecast (unseen period)",
                      yaxis_title="× seasonal normal", showlegend=False)
    st.plotly_chart(fig, config={"displayModeBar": False})
    if len(waves):
        protests = art.table("protests_test") if art.has("protests_test") else None
        rows = []
        for wave in waves.rename(columns={"peak heat": "peak"}).sort_values("peak", ascending=False).head(8).itertuples():
            first = ""
            if protests is not None:
                inside = protests[(protests["event_start_date"] >= wave.start) & (protests["event_start_date"] <= wave.end)]
                first_day = inside["event_start_date"].min()
                first = ", ".join(sorted(inside.loc[inside["event_start_date"] == first_day, "university_id"].unique())[:4])
            rows.append({"hot period": f"{wave.start:%d %b %Y} – {wave.end:%d %b}", "days": wave.days, "peak heat": f"{wave.peak:.2f}×",
                         "protests": wave.protests, "destructive": wave.destructive, "first protests (descriptive only)": first})
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.caption("'First protests' just lists who protested first in each hot period. It is a description, not a claim that they caused the rest.")

if art.has("hawkes_sensitivity"):
    st.markdown("### 4 · Who swings most with national waves")
    sens = art.table("hawkes_sensitivity").sort_values("extra protests per 100 elsewhere")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=sens["extra protests per 100 elsewhere"], y=sens["university_id"], mode="markers",
                             marker=dict(color=NB_GREEN, size=9),
                             error_x=dict(type="data", symmetric=False, color="#9FB8AC",
                                          array=sens["95% high"] - sens["extra protests per 100 elsewhere"],
                                          arrayminus=sens["extra protests per 100 elsewhere"] - sens["95% low"]),
                             hovertemplate="%{y}: %{x:.2f} extra per 100 elsewhere<extra></extra>"))
    fig.update_layout(height=620, title="Extra protests at each university per 100 protests elsewhere (95% interval, Model 2a)",
                      xaxis_title="extra protests per 100 elsewhere", margin=dict(l=10))
    st.plotly_chart(fig, config={"displayModeBar": False})
    st.caption("This tracks university size (rank correlation with number of protests ≈ 0.97): big universities ride national waves, "
               "they do not start them.")

footer(info["disclaimer"])
