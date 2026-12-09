"""Protest Watch: replay of the unseen test period, day by day.

Map = MODEL 1D next-day protest risk (Hawkes) + protests that actually started (red pins).
Feed = MODEL 8 grievance signals: messages flagged on the day they were sent, then marked hit / false alarm.
"""
import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from lib import artifacts as art
from lib import models
from lib.maps import locked_view
from lib.theme import (HEAT_RAMP, INK_MUTED, NB_GREEN, REFERENCE_GREY, SASRIA_GOLD, SASRIA_RED, SERIES_GREEN, footer, kpi,
                       page_header, rgb)

page_header("Protest Risk Watch", "Replay of the unseen test period: what the models saw each day, and what actually happened")
art.contract_warning()
info = art.manifest()

if not art.has("hawkes_daily", "universities"):
    art.pending("Protest Watch map", "hawkes_daily (MODEL 1D)")
    footer(info["disclaimer"])
    st.stop()

daily = art.table("hawkes_daily")
unis = art.table("universities").set_index("university_id")
protests = art.table("protests_test") if art.has("protests_test") else pd.DataFrame()
signals = art.table("grievance_signals") if art.has("grievance_signals") else pd.DataFrame()
national = models.national_heat()
heat_threshold = national["heat"].quantile(0.8)
days = national.index.sort_values()
first_day, last_day = days.min().date(), days.max().date()
window_days = int(art.headline("signal_window_days", 30))

# ---------- controls ----------
st.session_state.setdefault("day", first_day)
st.session_state.setdefault("playing", False)
c1, c2, c3, c4, c5 = st.columns([1, 1, 1.3, 4, 2])


def go_to_start():
    st.session_state.day, st.session_state.playing = first_day, False


def toggle_play():                       # runs before the rerun, so the button label below is already up to date
    st.session_state.playing = not st.session_state.playing


c1.button("Start", icon=":material/first_page:", width="stretch", on_click=go_to_start)
c2.button("Pause" if st.session_state.playing else "Play", icon=":material/pause:" if st.session_state.playing else ":material/play_arrow:",
          width="stretch", type="primary", on_click=toggle_play)
step = c3.segmented_control("Speed", ["1 day", "1 week"], default="1 day", label_visibility="collapsed") or "1 day"
focus = c5.selectbox("Focus", ["All universities"] + sorted(unis.index), label_visibility="collapsed")
focus_uni = None if focus == "All universities" else focus
st.session_state.setdefault("colour_by", "Expected protests tomorrow")


def province_layer(day_frame: pd.DataFrame, mode: str):
    geo = art.provinces_geojson()
    by_province = day_frame.join(unis["province"], on="university_id").groupby("province", observed=True)[["expected_hawkes", "expected_seasonal"]].sum()
    if mode == "Expected protests tomorrow":
        values = by_province["expected_hawkes"]
        scale = daily.join(unis["province"], on="university_id").groupby(["date", "province"], observed=True)["expected_hawkes"].sum()
    else:
        values = by_province["expected_hawkes"] / by_province["expected_seasonal"]
        grouped = daily.join(unis["province"], on="university_id").groupby(["date", "province"], observed=True)[["expected_hawkes", "expected_seasonal"]].sum()
        scale = grouped["expected_hawkes"] / grouped["expected_seasonal"]
    edges = np.quantile(scale, np.linspace(0, 1, len(HEAT_RAMP) + 1)[1:-1])     # fixed scale over the whole test period
    expected = by_province["expected_hawkes"]
    ratio = by_province["expected_hawkes"] / by_province["expected_seasonal"]
    rows = []
    for feature in geo["features"]:
        name = feature["properties"]["province"]
        value = float(values.get(name, 0.0))
        colour = rgb(HEAT_RAMP[int(np.searchsorted(edges, value))], 190)
        if name in by_province.index:
            line1 = f"{expected[name]:.2f} protests expected tomorrow"
            line2 = f"{ratio[name]:.2f}× normal for this time of year"
        else:
            line1, line2 = "no universities in the data", ""
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        for polygon in polygons:
            rows.append({"polygon": polygon[0], "fill": colour, "title": name, "line1": line1, "line2": line2})
    layer = pdk.Layer("PolygonLayer", rows, get_polygon="polygon", get_fill_color="fill", get_line_color=[255, 255, 255, 255],
                      line_width_min_pixels=1.2, pickable=True, stroked=True)
    return layer, edges


def shading_legend(edges: np.ndarray, mode: str) -> str:
    fmt = (lambda v: f"{v:.2f}") if mode == "Expected protests tomorrow" else (lambda v: f"{v:.2f}×")
    bounds = [None, *edges, None]
    items = []
    for colour, lo, hi in zip(HEAT_RAMP, bounds[:-1], bounds[1:]):
        text = f"under {fmt(hi)}" if lo is None else (f"{fmt(lo)} or more" if hi is None else f"{fmt(lo)}–{fmt(hi)}")
        items.append(f'<span style="display:inline-flex;align-items:center;gap:4px;margin-right:10px">'
                     f'<span style="width:14px;height:10px;border-radius:2px;background:{colour};border:1px solid #D9D6CC"></span>{text}</span>')
    what = "protests expected tomorrow in each province" if mode == "Expected protests tomorrow" else "tomorrow's forecast compared with normal for the season (1.00× = normal)"
    return (f'<div class="meta" style="font-size:.78rem;margin-bottom:2px"><b>Shading: {what}</b> '
            f'(same six steps for every day of the replay)<br/>{"".join(items)}</div>')


def message_state(row, today: pd.Timestamp) -> tuple[str, str]:
    reported = row["date_reported"]
    if pd.notna(row["protest_start"]) and row["protest_within_window"] == 1 and row["protest_start"] <= today:
        damage = " (turned destructive)" if row["protest_destructive"] == 1 else ""
        return "green", f"Hit: protest followed on {row['protest_start']:%d %b}{damage}, {int(row['days_to_protest'])} days after this message"
    if today >= reported + pd.Timedelta(days=window_days):
        return "", f"False alarm: no protest within {window_days} days"
    left = (reported + pd.Timedelta(days=window_days) - today).days
    return "gold", f"Watching: {left} days left in the {window_days}-day window"


def render():
    if st.session_state.playing:
        advance = 7 if step == "1 week" else 1
        nxt = st.session_state.day + dt.timedelta(days=advance)
        if nxt > last_day:
            st.session_state.playing = False
        else:
            st.session_state.day = nxt
    day = st.slider("Replay date", min_value=first_day, max_value=last_day, key="day", format="ddd D MMM YYYY",
                    label_visibility="collapsed")
    today = pd.Timestamp(day)
    day_frame = daily[daily["date"] == today]
    if focus_uni:
        day_view = day_frame[day_frame["university_id"] == focus_uni]
    else:
        day_view = day_frame

    started = protests[protests["event_start_date"] == today] if len(protests) else protests
    if focus_uni and len(started):
        started = started[started["university_id"] == focus_uni]
    sig_today = signals[signals["date_reported"] == today] if len(signals) else signals
    if focus_uni and len(sig_today):
        sig_today = sig_today[sig_today["university_id"] == focus_uni]
    flagged_today = sig_today[sig_today["flagged"]] if len(sig_today) else sig_today

    # ---------- KPIs ----------
    heat = national.loc[today, "heat"]
    k = st.columns(5)
    kpi(k[0], "Date", f"{today:%d %b %Y}", f"day {(today - days.min()).days + 1} of {len(days)} unseen days")
    kpi(k[1], "Protest pressure", f"{heat:.2f}×", "hot period: one of the busiest 20% of days" if heat >= heat_threshold
        else "1.00 = normal for this time of year")
    kpi(k[2], "Expected protests tomorrow", f"{day_view['expected_hawkes'].sum():.1f}", "the model's forecast, made today")
    n_destructive = int(started["destructive"].sum()) if len(started) else 0
    kpi(k[3], "Protests started today", f"{len(started)}", f"{n_destructive} destructive" if len(started) else "none recorded")
    if len(signals):
        sent = signals[(signals["date_reported"] <= today - pd.Timedelta(days=window_days)) & signals["flagged"]]
        if focus_uni:
            sent = sent[sent["university_id"] == focus_uni]
        hit = sent["protest_within_window"].mean() if len(sent) else np.nan
        base = signals.loc[signals["date_reported"] <= today - pd.Timedelta(days=window_days), "protest_within_window"].mean()
        kpi(k[4], "Warnings that came true", "—" if np.isnan(hit) else f"{hit:.0%}",
            f"of {len(sent):,} flagged messages · {base:.0%} for any message" if len(sent) else f"checked {window_days} days after each warning")
    else:
        kpi(k[4], "Warnings that came true", "—", "waiting for the notebook (MODEL 8)")

    left, right = st.columns([2.6, 1.25], gap="medium")
    # ---------- map ----------
    with left:
        mode_cols = st.columns([2, 1])
        mode = mode_cols[0].segmented_control("Colour provinces by", ["Expected protests tomorrow", "Compared with normal for the season"],
                                              key="colour_by", label_visibility="collapsed") or "Expected protests tomorrow"
        three_d = mode_cols[1].toggle("3D columns", value=False, help="Taller column = more protests expected tomorrow at that university")
        points = day_frame.join(unis, on="university_id")
        points["title"] = [f"{name} ({uid})" for name, uid in zip(points["name"], points["university_id"])]
        points["line1"] = [f"{v:.2f} protests expected tomorrow" for v in points["expected_hawkes"]]
        points["line2"] = [f"{h / s:.2f}× normal for this time of year" for h, s in zip(points["expected_hawkes"], points["expected_seasonal"])]
        shading, edges = province_layer(day_frame, mode)
        layers = [shading]
        if three_d:
            layers.append(pdk.Layer("ColumnLayer", points, get_position=["lon_approx", "lat_approx"], get_elevation="expected_hawkes",
                                    elevation_scale=180000, radius=14000, get_fill_color=rgb(NB_GREEN, 220), pickable=True, extruded=True))
        else:
            layers.append(pdk.Layer("ScatterplotLayer", points, get_position=["lon_approx", "lat_approx"], get_radius=9000,
                                    get_fill_color=rgb(NB_GREEN, 230), get_line_color=[255, 255, 255], stroked=True,
                                    line_width_min_pixels=1, pickable=True))
        if len(flagged_today):
            rings = flagged_today.groupby("university_id").size().rename("n").reset_index().join(unis, on="university_id")
            rings["title"] = rings["university_id"]
            rings["line1"] = [f"{n} flagged grievance message{'s' if n != 1 else ''} today" for n in rings["n"]]
            rings["line2"] = "see the feed on the right"
            layers.append(pdk.Layer("ScatterplotLayer", rings, get_position=["lon_approx", "lat_approx"], get_radius=26000,
                                    filled=False, stroked=True, get_line_color=rgb(SASRIA_GOLD), line_width_min_pixels=3, pickable=True))
        recent = protests[(protests["event_start_date"] <= today) & (protests["event_start_date"] > today - pd.Timedelta(days=3))] if len(protests) else protests
        if len(recent):
            pins = (recent.groupby(["university_id", "event_start_date"]).agg(n=("event_id", "size"), destructive=("destructive", "sum"))
                    .reset_index().join(unis, on="university_id"))
            pins["age"] = (today - pins["event_start_date"]).dt.days
            pins["fill"] = [rgb(SASRIA_RED, 255 if a == 0 else 110) for a in pins["age"]]
            pins["radius"] = 15000 + 6000 * np.sqrt(pins["n"])
            pins["title"] = [f"{n} protest{'s' if n != 1 else ''} at {uid}" for n, uid in zip(pins["n"], pins["university_id"])]
            pins["line1"] = [f"started {d:%d %b}{' (today)' if a == 0 else ''}" for d, a in zip(pins["event_start_date"], pins["age"])]
            pins["line2"] = [f"{int(d)} destructive" for d in pins["destructive"]]
            layers.append(pdk.Layer("ScatterplotLayer", pins, get_position=["lon_approx", "lat_approx"], get_radius="radius",
                                    get_fill_color="fill", get_line_color=[255, 255, 255], stroked=True, line_width_min_pixels=1.5,
                                    pickable=True))
        if three_d:                      # tilted: zoom in and shift the centre so South Africa still fills the frame
            views, view = locked_view(-30.3, 24.6, 4.8, pitch=45, bearing=-8)
        else:
            views, view = locked_view(-28.9, 25.2, 4.45)
        st.pydeck_chart(pdk.Deck(layers=layers, views=views, initial_view_state=view, map_provider="carto", map_style="light",
                                 # HTML lives in the template only: Streamlit escapes HTML inside data fields
                                 tooltip={"html": "<b>{title}</b><br/>{line1}<br/>{line2}",
                                          "style": {"backgroundColor": "white", "color": "#111", "fontSize": "12px"}}),
                        height=520)
        st.markdown(shading_legend(edges, mode), unsafe_allow_html=True)
        st.markdown('<div class="meta" style="font-size:.78rem">'
                    '<span class="dot" style="background:#0B3D2E"></span>university (approximate main-campus location) &nbsp; '
                    '<span class="dot red"></span>protest started (faded = last 3 days) &nbsp; '
                    '<span class="ring"></span>flagged grievance message today</div>', unsafe_allow_html=True)

        # national heat strip with today's marker
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=national.index, y=national["expected_seasonal"], name="Normal for the season", line=dict(color=REFERENCE_GREY, width=1.5, dash="dash")))
        fig.add_trace(go.Scatter(x=national.index, y=national["expected_hawkes"], name="Model's forecast (made the day before)", line=dict(color=SERIES_GREEN, width=2)))
        fig.add_trace(go.Bar(x=national.index, y=national["observed"], name="Protests that day", marker_color="rgba(229,57,46,0.28)"))
        fig.add_vline(x=today, line_color="#111", line_width=1)
        fig.update_layout(height=210, title=dict(text="Protests per day across the country: forecast vs what happened", font=dict(size=13)),
                          hovermode="x unified", bargap=0, margin=dict(t=55, b=5))
        st.plotly_chart(fig, config={"displayModeBar": False})

    # ---------- feed ----------
    with right:
        st.markdown("#### Early-warning messages")
        st.caption(f"Student grievance reports, scored on the day they were logged. A gold ring means the model thinks "
                   f"a protest may follow within {window_days} days.")
        if not len(signals):
            art.pending("Signal feed", "grievance_signals (MODEL 8)")
            return
        model_name = art.headline("signal_model", "")
        signal_score = round(100 * art.headline("signal_auc", 0))
        words_score = round(100 * art.headline("signal_words_auc", 0))
        st.markdown(f'<span class="chip">scored on: report history and details</span>'
                    f'<span class="chip">right {signal_score} times in 100</span>'
                    f'<span class="chip">wording alone: {words_score} in 100 (guessing: 50)</span>',
                    unsafe_allow_html=True, help=f"Model: {model_name}. 'Right {signal_score} times in 100': shown one message that was "
                    f"followed by a protest and one that wasn't, the model ranks the right one higher {signal_score} times in 100 "
                    f"(AUC {art.headline('signal_auc', 0):.3f}).")
        # alerts: protests starting today, and whether the feed had warned about them
        for row in started.head(3).itertuples():
            warn = signals[(signals["protest_event_id"] == row.event_id) & (signals["date_reported"] < today)]
            if len(warn) and warn["flagged"].any():
                first = warn[warn["flagged"]].iloc[0]
                note = f"Warned <b>{(today - first['date_reported']).days} days earlier</b> by a flagged {first['reporting_channel']} message"
                st.toast(f"Protest at {row.university_id}: flagged {(today - first['date_reported']).days} days ago", icon=":material/campaign:")
            elif len(warn):
                note = f"Its grievance was logged {(today - warn.iloc[0]['date_reported']).days} days earlier but was not flagged (risk score {warn.iloc[0]['risk']:.0%})"
            else:
                note = "Its grievance was logged before the replay began, so the feed never scored it"
            risk = f" · chance of damage (model): {row.escalation_risk:.0%}" if hasattr(row, "escalation_risk") else ""
            outcome = "turned destructive" if row.destructive == 1 else "stayed peaceful"
            st.markdown(f'<div class="card alert"><div class="meta"><span class="dot red"></span>PROTEST STARTED · {row.university_id} · {row.primary_grievance}</div>'
                        f'<div class="body">{note}</div><div class="meta">{row.event_type}{risk} · outcome: {outcome}</div></div>',
                        unsafe_allow_html=True)
        if len(started) > 3:
            st.caption(f"…and {len(started) - 3} more protests started today")

        shown = flagged_today.sort_values("risk", ascending=False).head(2)
        if not len(shown):
            st.markdown(f'<div class="card calm"><div class="meta">No message crossed the alert line today '
                        f'({len(sig_today):,} grievances logged).</div></div>', unsafe_allow_html=True)
        for row in shown.to_dict("records"):
            chip_class, state = message_state(row, today)
            st.markdown(f'<div class="card flag"><div class="meta"><span class="ring"></span>{row["reporting_channel"]} · {row["university_id"]} · '
                        f'{row["campus_name"]} · {row["date_reported"]:%d %b}</div>'
                        f'<div class="body">“{row["grievance_description"]}”</div>'
                        f'<span class="chip gold">protest risk {row["risk"]:.0%}</span><span class="chip">{row["category"]}</span>'
                        f'<span class="chip">{int(row["previous_reports_count"])} earlier reports</span>'
                        f'<div class="meta" style="margin-top:.35rem"><span class="chip {chip_class}">{state}</span></div></div>',
                        unsafe_allow_html=True)
        if len(flagged_today) > 2:
            st.caption(f"…and {len(flagged_today) - 2} more messages flagged today")

        # open alerts from earlier days that are still inside their window
        open_alerts = signals[signals["flagged"] & (signals["date_reported"] < today)
                              & (signals["date_reported"] > today - pd.Timedelta(days=window_days))]
        if focus_uni:
            open_alerts = open_alerts[open_alerts["university_id"] == focus_uni]
        resolved = open_alerts[(open_alerts["protest_within_window"] == 1) & (open_alerts["protest_start"] <= today)]
        st.markdown(f'<div class="meta" style="font-size:.78rem;color:{INK_MUTED}">Last {window_days} days: '
                    f'{len(open_alerts):,} flagged messages, {len(resolved):,} already followed by a protest.</div>',
                    unsafe_allow_html=True)
        st.caption("Messages are simulated grievance records from the competition data. The location is the campus the grievance came from. "
                   "A message is flagged if its risk score is in the top 10%, a line fixed before the replay period.")


fragment = st.fragment(run_every=1.3 if st.session_state.playing else None)(render)
fragment()

with st.expander("How to read this page"):
    st.markdown(f"""
- **This is a replay, not live data.** It starts on **{first_day:%d %b %Y}**, the first day the models had never seen.
  Every forecast on screen was made without knowing what happened next. Press **Play** to watch the days go by.
- **Map colours** show how many protests the model expected the next day. Darker means more.
- **Red dots** are protests that actually started. **Gold rings** are campuses where a warning message was logged that day.
- **"Protest pressure"** compares the model's forecast with what is normal for that time of year.
  Above 1.00 means busier than usual for the season.
- **There are no arrows between campuses.** We tested whether one protest sets off others and found no sign of it.
  Protests come in waves that share a cause (such as registration season or funding delays). See *Does protest spread?*.
- **About the warnings:** the model looks at a grievance's history, mainly how often it was reported before.
  The wording of a message on its own tells us nothing, so it is shown for context only.
""")
    st.caption(f"For analysts: map and forecast line = MODEL 1D Hawkes next-day intensity (AUC {art.headline('early_warning_auc', float('nan')):.3f} "
               f"vs {art.headline('seasonal_auc', float('nan')):.3f} seasonal-only, unseen period). Warnings = MODEL 8 "
               f"({art.headline('signal_model', '')}, AUC {art.headline('signal_auc', float('nan')):.3f}; TF-IDF words only "
               f"{art.headline('signal_words_auc', float('nan')):.3f}). No contagion: MODEL 1F.")
footer(info["disclaimer"])
