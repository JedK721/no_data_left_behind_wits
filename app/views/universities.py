"""University profile. Deep link: /university?uni=WITS"""
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from lib import artifacts as art
from lib.maps import locked_view
from lib.theme import (NB_GREEN, REFERENCE_GREY, SASRIA_RED, SERIES_GOLD, SERIES_GREEN, SERIES_RED, footer, kpi, page_header, rgb)

art.contract_warning()
info = art.manifest()
if not art.has("universities"):
    page_header("Universities", "")
    art.pending("University profiles", "universities")
    st.stop()

unis = art.table("universities").set_index("university_id")
options = sorted(unis.index)
requested = st.query_params.get("uni", "WITS")
page_header("University profile", "One university at a time · share a link to any view with ?uni=CODE")
chosen = st.selectbox("University", options, index=options.index(requested) if requested in options else 0,
                      format_func=lambda u: f"{u} · {unis.loc[u, 'name']}", label_visibility="collapsed")
st.query_params["uni"] = chosen
row = unis.loc[chosen]
st.markdown(f"### {row['name']}  \n<span class='meta'>{row['province']} · {row.get('institution_type', '')} · "
            f"link: <code>?uni={chosen}</code></span>", unsafe_allow_html=True)


def lookup(name, column, default=float("nan")):
    if not art.has(name):
        return default
    frame = art.table(name).set_index("university_id")
    return frame.loc[chosen, column] if chosen in frame.index and column in frame.columns else default


def money(value, sign=""):
    return "pending" if pd.isna(value) else f"{sign}R{value:,.0f}m"


def share(value):
    return "pending" if pd.isna(value) else f"{value:.0%}"


k = st.columns(5)
kpi(k[0], "Protests a year", ("pending" if pd.isna(lookup('university_losses', 'protests per year')) else f"{lookup('university_losses', 'protests per year'):.0f}"), "MODEL 3 (2011–2026, synthetic)")
kpi(k[1], "Chance of turning destructive", share(lookup('university_losses', 'P(destructive)')), "MODEL 3 posterior median")
kpi(k[2], "Expected insured loss", money(lookup('risk_price', 'expected loss (R m)')), "next year, 2025 rand (MODEL 5C)")
kpi(k[3], "Risk price", money(lookup('risk_price', 'risk price (R m)')), f"R{lookup('risk_price', 'price per R1,000 insured (R)'):.2f} per R1,000 insured")
saving = lookup("risk_price_engagement", "saving (R m)")
kpi(k[4], "If every grievance is engaged", money(saving, "−"), f"price cut {share(lookup('risk_price_engagement', 'price cut'))} (MODEL 5D, association)")

left, right = st.columns([2.2, 1])
with left:
    if art.has("hawkes_daily"):
        daily = art.table("hawkes_daily")
        series = daily[daily["university_id"] == chosen].set_index("date").resample("W").sum()
        fig = go.Figure()
        fig.add_trace(go.Bar(x=series.index, y=series["observed"], name="Protests (week)", marker_color="rgba(229,57,46,0.35)"))
        fig.add_trace(go.Scatter(x=series.index, y=series["expected_seasonal"], name="Seasonal normal", line=dict(color=REFERENCE_GREY, dash="dash")))
        fig.add_trace(go.Scatter(x=series.index, y=series["expected_hawkes"], name="Hawkes forecast", line=dict(color=SERIES_GREEN, width=2)))
        fig.update_layout(height=330, title="Unseen period: weekly protests vs one-day-ahead forecasts (MODEL 1D)", hovermode="x unified", bargap=0.1)
        st.plotly_chart(fig, config={"displayModeBar": False})
    if art.has("protests_test"):
        test = art.table("protests_test")
        test = test[test["university_id"] == chosen]
        if len(test) and "escalation_risk" in test:
            bands = pd.qcut(test["escalation_risk"], 5, labels=["Lowest 20%", "2nd", "Middle", "4th", "Highest 20%"], duplicates="drop")
            rates = test.groupby(bands, observed=True)["destructive"].mean()
            fig = go.Figure(go.Bar(x=rates.index.astype(str), y=rates * 100, marker_color=[SERIES_GREEN, SERIES_GREEN, REFERENCE_GREY, SERIES_GOLD, SERIES_RED][:len(rates)],
                                   text=[f"{v:.0%}" for v in rates], textposition="outside"))
            fig.update_layout(height=280, title=f"Did the escalation model rank this university's protests well? ({len(test)} unseen protests)",
                              yaxis_title="% that turned destructive", xaxis_title="MODEL 2A predicted-risk band")
            st.plotly_chart(fig, config={"displayModeBar": False})
with right:
    mini_views, mini_state = locked_view(row["lat_approx"], row["lon_approx"], 5.2)        # fixed, no panning away
    deck = pdk.Deck(layers=[pdk.Layer("ScatterplotLayer", pd.DataFrame([{"lon": row["lon_approx"], "lat": row["lat_approx"]}]),
                                      get_position=["lon", "lat"], get_radius=12000, get_fill_color=rgb(SASRIA_RED))],
                    views=mini_views, initial_view_state=mini_state, map_provider="carto", map_style="light")
    st.pydeck_chart(deck, height=230)
    st.caption(f"Approximate main-campus location · {row.get('main_town', '')}")
    if art.has("hawkes_sensitivity"):
        sens = art.table("hawkes_sensitivity").set_index("university_id")
        if chosen in sens.index:
            rank = int(sens["extra protests per 100 elsewhere"].rank(ascending=False)[chosen])
            st.markdown(f"**Swing with national waves:** {sens.loc[chosen, 'extra protests per 100 elsewhere']:.2f} extra protests per 100 "
                        f"elsewhere (rank {rank} of {len(sens)}). MODEL 1C")
    if art.has("grievance_signals"):
        sig = art.table("grievance_signals")
        sig = sig[(sig["university_id"] == chosen) & sig["flagged"]]
        if len(sig):
            st.markdown(f"**Grievance feed (MODEL 8):** {len(sig):,} flagged messages in the unseen period; "
                        f"{sig['protest_within_window'].mean():.0%} were followed by a protest within "
                        f"{art.headline('signal_window_days', 30)} days.")
    if art.has("university_losses"):
        losses = art.table("university_losses").set_index("university_id")
        if chosen in losses.index:
            r = losses.loc[chosen]
            st.markdown(f"**Why it loses what it loses (MODEL 3):** expected R{r['expected loss per year (R m)']:,.0f}m a year "
                        f"(95% R{r['loss 95% low']:,.0f}–{r['loss 95% high']:,.0f}m) vs observed R{r['observed loss per year (R m)']:,.0f}m. "
                        f"Across universities, differences in loss come mostly from *how often* they protest.")

if art.has("risk_price"):
    st.markdown("#### All universities: risk price now vs if every grievance is engaged first")
    price = art.table("risk_price_engagement") if art.has("risk_price_engagement") else None
    if price is not None:
        price = price.sort_values("price now (R m)")
        colours = [SASRIA_RED if u == chosen else REFERENCE_GREY for u in price["university_id"]]
        fig = go.Figure()
        fig.add_trace(go.Bar(y=price["university_id"], x=price["price now (R m)"], orientation="h", name="price now", marker_color=colours))
        fig.add_trace(go.Bar(y=price["university_id"], x=price["price if engaging (R m)"], orientation="h", name="if engaging every grievance",
                             marker_color=NB_GREEN))
        fig.update_layout(barmode="group", height=720, xaxis_title="R million per year (2025 rand)", bargap=0.25, margin=dict(l=10))
        st.plotly_chart(fig, config={"displayModeBar": False})
        st.caption("Indicative only, not a Sasria tariff. Selected university highlighted in red.")
footer(info["disclaimer"])
