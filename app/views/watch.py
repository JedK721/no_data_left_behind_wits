"""Protest Watch: replay of the unseen test period, day by day.

Map = Model 2b next-day protest forecast (Hawkes) + protests that actually started (red dots).
Feed = Model 2e grievance signals: messages flagged on the day they were sent, then marked "came true" / "false alarm".
Filters: province, then university (the list follows the province). Universities sit in the province of their main campus.
"""
import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import sa_map
from lib import research
from lib.theme import HEAT_RAMP, INK, REFERENCE_GREY, SERIES_GREEN, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Next wave", "Is a national protest wave building, where will protests come in the next 7 days, and who should be engaged first")
art.contract_warning()
info = art.manifest()
research.show(compact=True, key="panel_research_strip")

if not art.has("hawkes_daily", "universities"):
    art.pending("Protest Watch map", "hawkes_daily (Model 2b)")
    footer(info["disclaimer"])
    st.stop()

daily = art.table("hawkes_daily")
unis = art.table("universities").set_index("university_id")
protests = art.table("protests_test") if art.has("protests_test") else pd.DataFrame()
signals = art.table("grievance_signals") if art.has("grievance_signals") else pd.DataFrame()
days = pd.DatetimeIndex(sorted(daily["date"].unique()))
first_day, last_day = days.min().date(), days.max().date()
window_days = int(art.headline("signal_window_days", 30))
ALL_PROVINCES, ALL_UNIVERSITIES = "All provinces", "All universities"
EXPECTED, VS_NORMAL = "Protests", "vs normal"
TOMORROW, NEXT_WEEK = "Tomorrow", "Next 7 days"
weekly = art.table("hawkes_week") if art.has("hawkes_week") else pd.DataFrame()


@st.cache_data(show_spinner=False)
def scope_series(ids: tuple) -> pd.DataFrame:
    """Daily totals for a set of universities, with 'pressure' = forecast ÷ normal for the season."""
    frame = (daily[daily["university_id"].isin(ids)]
             .groupby("date")[["expected_hawkes", "expected_seasonal", "observed", "observed_destructive"]].sum())
    frame["heat"] = frame["expected_hawkes"] / frame["expected_seasonal"]
    return frame


# ---------- controls: replay + filters ----------
st.session_state.setdefault("day", first_day)
st.session_state.setdefault("playing", False)
st.session_state.setdefault("province", ALL_PROVINCES)
st.session_state.setdefault("university", ALL_UNIVERSITIES)
st.session_state.setdefault("colour_by", EXPECTED)
st.session_state.setdefault("map_version", 0)
st.session_state.setdefault("horizon", NEXT_WEEK if len(weekly) else TOMORROW)


def go_to_start():
    st.session_state.day, st.session_state.playing = first_day, False


def toggle_play():                       # runs before the rerun, so the button label below is already up to date
    st.session_state.playing = not st.session_state.playing


def forget_map_click():                 # a dropdown choice replaces whatever was clicked on the map:
    st.session_state.map_version += 1    # a fresh map has no old click for the browser to send again


def province_changed():                  # a new province resets the university choice
    st.session_state.university = ALL_UNIVERSITIES
    forget_map_click()


# a click on the map (handled further down) is applied here, before the dropdowns are drawn, so they follow it
picked = st.session_state.pop("map_pick", None)
if picked and picked.get("all"):
    st.session_state.province, st.session_state.university = ALL_PROVINCES, ALL_UNIVERSITIES
elif picked and picked.get("university") in unis.index:
    st.session_state.university = picked["university"]
    st.session_state.province = unis.loc[picked["university"], "province"]
elif picked and picked.get("province") in set(unis["province"]):
    st.session_state.province, st.session_state.university = picked["province"], ALL_UNIVERSITIES


with st.container(border=True, key="panel_controls"):
    c = st.columns([1.0, 1.0, 1.6, 1.8, 2.2], vertical_alignment="bottom")
    c[0].button("Start", icon=":material/first_page:", width="stretch", on_click=go_to_start, help="Go back to the first day")
    c[1].button("Pause" if st.session_state.playing else "Play",
                icon=":material/pause:" if st.session_state.playing else ":material/play_arrow:",
                width="stretch", type="primary", on_click=toggle_play)
    step = c[2].segmented_control("Replay speed", ["1 day", "1 week"], default="1 day") or "1 day"
    province = c[3].selectbox("Province", [ALL_PROVINCES] + sorted(unis["province"].unique()), key="province",
                              on_change=province_changed)
    in_province = unis if province == ALL_PROVINCES else unis[unis["province"] == province]
    university = c[4].selectbox("University", [ALL_UNIVERSITIES] + sorted(in_province.index), key="university",
                                on_change=forget_map_click,
                                format_func=lambda u: (u if province == ALL_PROVINCES else f"All universities in {province}")
                                if u == ALL_UNIVERSITIES else f"{u} · {unis.loc[u, 'name']}")

if university != ALL_UNIVERSITIES:
    scope_ids, scope_name = [university], unis.loc[university, "name"]
    focus_province = unis.loc[university, "province"]
elif province != ALL_PROVINCES:
    scope_ids, scope_name, focus_province = list(in_province.index), province, province
else:
    scope_ids, scope_name, focus_province = list(unis.index), "South Africa", None
series = scope_series(tuple(sorted(scope_ids)))
heat_threshold = series["heat"].quantile(0.8)


# ---------- map pieces ----------
def horizon_frame(horizon: str) -> pd.DataFrame:
    """Forecast table for the chosen horizon, with the same two columns: expected and normal for the season."""
    if horizon == NEXT_WEEK and len(weekly):
        return weekly.rename(columns={"expected_week": "expected", "expected_week_seasonal": "normal"})
    return daily.rename(columns={"expected_hawkes": "expected", "expected_seasonal": "normal"})


@st.cache_data(show_spinner=False)
def shading_edges(mode: str, horizon: str) -> np.ndarray:
    """One fixed colour scale per mode and horizon, from every province on every day of the replay."""
    by_day = horizon_frame(horizon).join(unis["province"], on="university_id").groupby(["date", "province"], observed=True)[
        ["expected", "normal"]].sum()
    values = by_day["expected"] if mode == EXPECTED else by_day["expected"] / by_day["normal"]
    return np.quantile(values, np.linspace(0, 1, len(HEAT_RAMP) + 1)[1:-1])


def province_values(today: pd.Timestamp, mode: str, horizon: str) -> pd.DataFrame:
    """Per province: the value that sets its colour, and two hover lines."""
    frame = horizon_frame(horizon)
    by_province = frame[frame["date"] == today].join(unis["province"], on="university_id").groupby("province", observed=True)[
        ["expected", "normal"]].sum()
    ratio = by_province["expected"] / by_province["normal"]
    window = "tomorrow" if horizon == TOMORROW else "in the next 7 days"
    return pd.DataFrame({"value": by_province["expected"] if mode == EXPECTED else ratio,
                         "line1": [f"{v:.2f} protests expected {window}" for v in by_province["expected"]],
                         "line2": [f"{r:.2f}× normal for this time of year" for r in ratio]}, index=by_province.index)


def legend_html(edges: np.ndarray, mode: str, horizon: str) -> str:
    fmt = (lambda v: f"{v:.2f}") if mode == EXPECTED else (lambda v: f"{v:.2f}×")
    bounds = [None, *edges, None]
    steps = []
    for colour, lo, hi in zip(HEAT_RAMP, bounds[:-1], bounds[1:]):
        text = f"under {fmt(hi)}" if lo is None else (f"{fmt(lo)} or more" if hi is None else f"{fmt(lo)}–{fmt(hi)}")
        steps.append(f'<span class="key"><span class="swatch" style="background:{colour}"></span>{text}</span>')
    window = "tomorrow" if horizon == TOMORROW else "in the next 7 days"
    what = (f"Protests expected {window} in each province" if mode == EXPECTED
            else f"Forecast {window} compared with normal for the season (1.00× = normal)")
    markers = ('<span class="key"><span class="dot uni"></span>university</span>'
               '<span class="key"><span class="dot red"></span>protest started (faded: last 3 days)</span>'
               '<span class="key"><span class="ring"></span>warning message logged today</span>'
               '<span class="key"><span class="border-line dashed"></span>province border</span>')
    return (f'<div class="map-legend"><div><b>{what}</b></div><div>{"".join(steps)}</div><div>{markers}</div></div>')


def message_state(row, today: pd.Timestamp) -> tuple[str, str]:
    reported = row["date_reported"]
    if pd.notna(row["protest_start"]) and row["protest_within_window"] == 1 and row["protest_start"] <= today:
        damage = " (turned destructive)" if row["protest_destructive"] == 1 else ""
        return "green", f"Came true: a protest started on {row['protest_start']:%d %b}{damage}, {int(row['days_to_protest'])} days after this message"
    if today >= reported + pd.Timedelta(days=window_days):
        return "", f"False alarm: no protest within {window_days} days"
    left = (reported + pd.Timedelta(days=window_days) - today).days
    return "gold", f"Watching: {left} of {window_days} days left"


# ---------- watchlist (the early-warning answer: who needs attention, why, what is at stake, what to do) ----------
destructive_share = (art.table("university_destructive_share").set_index("university_id")["destructive_share"]
                     if art.has("university_destructive_share") else pd.Series(dtype=float))
cost_per_destructive = art.headline("cost_per_destructive_protest_r")


@st.cache_data(show_spinner=False)
def level_edges(horizon: str) -> tuple[float, float]:
    """Fixed scale for the whole replay: 'High' = top 10% of university-days by expected damaging protests, 'Watch' = next 20%."""
    if horizon == NEXT_WEEK and len(weekly):
        expected = weekly.set_index("university_id")["expected_week"]
    else:
        expected = daily.set_index("university_id")["expected_hawkes"]
    damaging = expected * destructive_share.reindex(expected.index).fillna(destructive_share.mean() if len(destructive_share) else 0.2).to_numpy()
    return float(damaging.quantile(0.70)), float(damaging.quantile(0.90))


def watchlist_rows(today: pd.Timestamp, horizon: str) -> pd.DataFrame:
    if horizon == NEXT_WEEK and len(weekly):
        frame = weekly[weekly["date"] == today].set_index("university_id")
        expected, normal = frame["expected_week"], frame["expected_week_seasonal"]
    else:
        frame = daily[daily["date"] == today].set_index("university_id")
        expected, normal = frame["expected_hawkes"], frame["expected_seasonal"]
    share = destructive_share.reindex(expected.index).fillna(destructive_share.mean() if len(destructive_share) else 0.2)
    damaging = expected * share
    watch, high = level_edges(horizon)
    open_warnings = pd.Series(0, index=expected.index)
    if len(signals):
        recent = signals[signals["flagged"] & (signals["date_reported"] <= today)
                         & (signals["date_reported"] > today - pd.Timedelta(days=window_days))]
        still_open = recent[~((recent["protest_within_window"] == 1) & (recent["protest_start"] <= today))]
        open_warnings = still_open.groupby("university_id").size().reindex(expected.index, fill_value=0)
    rows = pd.DataFrame({"university": list(expected.index), "name": [unis.loc[u, "name"] for u in expected.index],
                         "level": np.where(damaging >= high, "High", np.where(damaging >= watch, "Watch", "Normal")),
                         "chance": 100 * (1 - np.exp(-expected)), "vs normal": expected / normal, "warnings": open_warnings.to_numpy(),
                         "at stake": damaging * (cost_per_destructive or np.nan) / 1e6}, index=expected.index)
    pressure_high = rows["vs normal"] >= 1.2
    rows["action"] = np.where(rows["warnings"] > 0,
                              [f"Engage {n} grievance{'s' if n != 1 else ''} now" for n in rows["warnings"]],
                              np.where((rows["level"] == "High") | pressure_high, "Meet students & SRC", "Keep monitoring"))
    return rows.sort_values("at stake" if cost_per_destructive else "chance", ascending=False)


def show_watchlist(today: pd.Timestamp, horizon: str):
    """Who to engage first: compact list beside the map, ranked by insured loss at stake."""
    window = "tomorrow" if horizon == TOMORROW else "in the next 7 days"
    panel_heading(":material/format_list_numbered:", "Who to engage first",
                  f"Ranked by insured loss at stake {window}. Engagement, not security.")
    rows = watchlist_rows(today, horizon).loc[lambda r: r.index.isin(scope_ids)]
    shown = rows.head(10)
    st.dataframe(shown, hide_index=True, width="stretch", height=min(390, 38 + 35 * len(shown)),
                 column_order=["university", "level", "chance", "at stake", "action"],
                 column_config={
                     "university": st.column_config.TextColumn("Uni", width="small", help="University code; hover the map for the name"),
                     "level": st.column_config.TextColumn("Level", width="small",
                                                          help="High: among the riskiest 10% of the whole replay. Watch: the next 20%."),
                     "chance": st.column_config.ProgressColumn("Chance", format="%.0f%%", min_value=0, max_value=100, width="small",
                                                               help=f"Chance of at least one protest {window}."),
                     "at stake": st.column_config.NumberColumn("At stake", format="R%.1fm", width="small",
                                                               help="Expected protests × share that turn destructive × average insured loss of a "
                                                                    "destructive protest (2025 rand)."),
                     "action": st.column_config.TextColumn("First action", width="medium"),
                 })
    extra = f" {len(rows) - len(shown)} more not shown: pick a province to narrow the list." if len(rows) > len(shown) else ""
    st.caption("Open warnings come first: a grievance flagged in the last "
               f"{window_days} days with no protest yet.{extra} See Act → Stakeholder playbook for who does what.")


@st.cache_data(show_spinner=False)
def national_week() -> pd.DataFrame:
    if not len(weekly):
        return pd.DataFrame()
    return weekly.groupby("date")[["expected_week", "expected_week_seasonal", "observed_week"]].sum(min_count=1)


def show_wave_panel(today: pd.Timestamp):
    """Next-wave alert: the national 7-day forecast against the alert level, with the waves that happened shaded."""
    national = national_week()
    with st.container(border=True, key="panel_wave"):
        if not len(national) or art.headline("wave_alert_level") is None:
            panel_heading(":material/tsunami:", "Next wave")
            art.pending("Next-wave alert", "wave_alert_scores (Model 2d, notebook cell MODEL_1G_week_ahead)")
            return
        level, wave_level = art.headline("wave_alert_level"), art.headline("wave_level")
        forecast = float(national.loc[today, "expected_week"])
        normal = float(national.loc[today, "expected_week_seasonal"])
        alert_on = forecast >= level
        status, colour = ("Wave alert: ON", "alert") if alert_on else ("No wave expected", "calm")
        info_col, chart_col = st.columns([1, 2.6], gap="medium")
        with info_col:
            panel_heading(":material/tsunami:", "Next wave", "National: all 26 universities, the next 7 days.")
            st.markdown(f'<div class="card {colour}"><div class="body"><b>{status}</b></div>'
                        f'<div class="meta">{forecast:,.0f} protests expected in the next 7 days, {forecast / normal:.2f}× normal for '
                        f'the season. Alert level: {level:,.0f}.</div></div>', unsafe_allow_html=True)
            if art.has("wave_alert_scores"):
                scores = art.table("wave_alert_scores").set_index("index")
                main, season = scores["Hawkes, size-aware (main model)"], scores["Seasonal only (Poisson)"]
                n_waves = len(art.table("wave_episodes")) if art.has("wave_episodes") else None
                caught = main["waves caught"]
                lines = [f"Caught <b>{caught:.0%}</b> of the{f' {n_waves}' if n_waves else ''} waves in the replay; "
                         f"<b>{main['waves caught before they began']:.0%}</b> before they began",
                         f"<b>{main['alerts that came true']:.0%}</b> of alert days were real wave days "
                         f"(calendar alone: {season['alerts that came true']:.0%})",
                         f"Warning: about <b>{main['median days of warning (caught waves)']:.0f} days</b> ahead "
                         f"(calendar alone: {season['median days of warning (caught waves)']:.0f})"]
                st.markdown('<div class="meta" style="font-size:.88rem;line-height:1.6">How it did on days it never saw:<br>'
                            + "<br>".join(f"· {line}" for line in lines) + "</div>", unsafe_allow_html=True)
        with chart_col:
            fig = go.Figure()
            if art.has("wave_episodes"):
                for episode in art.table("wave_episodes").itertuples():
                    fig.add_vrect(x0=episode.start, x1=episode.end, fillcolor="#FDE9B0", opacity=0.8, line_width=0, layer="below")
            fig.add_trace(go.Scatter(x=national.index, y=national["observed_week"], name="What happened (next 7 days)",
                                     line=dict(color="#9C9C96", width=1)))
            fig.add_trace(go.Scatter(x=national.index, y=national["expected_week_seasonal"], name="Normal for the season",
                                     line=dict(color=REFERENCE_GREY, width=1.4, dash="dash")))
            fig.add_trace(go.Scatter(x=national.index, y=national["expected_week"], name="Forecast, next 7 days",
                                     line=dict(color=SERIES_RED, width=2)))
            fig.add_hline(y=level, line_color=SERIES_RED, line_dash="dot", line_width=1,
                          annotation_text="alert level", annotation_position="top left", annotation_font_color=INK)
            fig.add_vline(x=today, line_color=INK, line_width=1.4)
            fig.update_layout(height=300, margin=dict(t=10, b=10), hovermode="x unified", yaxis_title="protests in the next 7 days",
                              legend=dict(y=-0.2))
            st.plotly_chart(fig, config={"displayModeBar": False})
            st.caption("Gold bands: the waves that happened (the busiest 20% of weeks). The black line is the replay date; press Play to "
                       "watch the forecast move. Every wave in the replay came in registration season (January to April), so the calendar "
                       "sees them coming; the model adds how big and how long each one gets.")


def render():
    if st.session_state.playing:
        nxt = st.session_state.day + dt.timedelta(days=7 if step == "1 week" else 1)
        if nxt > last_day:
            st.session_state.playing = False
        else:
            st.session_state.day = nxt
    day = st.slider("Replay date", min_value=first_day, max_value=last_day, key="day", format="ddd D MMM YYYY")
    today = pd.Timestamp(day)
    day_frame = daily[daily["date"] == today]
    day_view = day_frame[day_frame["university_id"].isin(scope_ids)]
    started = protests[(protests["event_start_date"] == today) & protests["university_id"].isin(scope_ids)] if len(protests) else protests
    sig_scope = signals[signals["university_id"].isin(scope_ids)] if len(signals) else signals
    sig_today = sig_scope[sig_scope["date_reported"] == today] if len(sig_scope) else sig_scope
    flagged_today = sig_today[sig_today["flagged"]] if len(sig_today) else sig_today

    # ---------- headline numbers ----------
    heat = series.loc[today, "heat"]
    k = []
    k.append(kpi_card("Date", f"{today:%d %b %Y}", f"day {(today - days.min()).days + 1} of {len(days)} in the replay",
        help="The replay covers the period no model was trained on, so every forecast was made without knowing what came next."))
    horizon = st.session_state.get("horizon") or (NEXT_WEEK if len(weekly) else TOMORROW)
    level = art.headline("wave_alert_level")
    national = national_week()
    if level is not None and len(national):
        on = national.loc[today, "expected_week"] >= level
        k.append(kpi_card("Next wave", "Alert ON" if on else "No wave", "national, next 7 days",
            help="The national 7-day forecast against the alert level (Model 2d). See the Next wave panel below."))
    else:
        k.append(kpi_card("Protest pressure", f"{heat:.2f}×", "1.00 = normal for this time of year",
            help=f"Tomorrow's forecast for {scope_name} divided by what is normal for the season."))
    frame = horizon_frame(horizon)
    expected_now = frame[(frame["date"] == today) & frame["university_id"].isin(scope_ids)]["expected"].sum()
    k.append(kpi_card(f"Expected protests {'tomorrow' if horizon == TOMORROW else 'next 7 days'}", f"{expected_now:.1f}",
        f"forecast for {scope_name}", help="Made using only protests already seen (Model 2b for tomorrow, Model 2d for 7 days)."))
    n_destructive = int(started["destructive"].sum()) if len(started) else 0
    k.append(kpi_card("Protests started today", f"{len(started)}", f"{n_destructive} destructive" if len(started) else "none recorded",
        help="Protests that actually began on this date (red dots on the map)."))
    if len(signals):
        closed = sig_scope[sig_scope["date_reported"] <= today - pd.Timedelta(days=window_days)]
        sent = closed[closed["flagged"]]
        hit = sent["protest_within_window"].mean() if len(sent) else np.nan
        k.append(kpi_card("Warnings that came true", "—" if np.isnan(hit) else f"{hit:.0%}",
            f"of {len(sent):,} warnings · {closed['protest_within_window'].mean():.0%} for any message" if len(sent)
            else f"first results after {window_days} days",
            help=f"Of the warning messages old enough to judge, how many were followed by a protest within {window_days} days."))
    else:
        k.append(kpi_card("Warnings that came true", "—", "waiting for the notebook (Model 2e)"))

    kpi_row(k)
    show_wave_panel(today)

    left, right = st.columns([1.45, 1], gap="medium")
    # ---------- map (adapted from the majorities-at-risk dashboard) ----------
    with left, st.container(border=True, key="panel_map"):
        panel_heading(":material/map:", "Where protests are expected",
                      f"Showing {scope_name}. Darker provinces: more protests expected." if mode_now() == EXPECTED
                      else f"Showing {scope_name}. Darker provinces: busier than normal for the season.")
        controls = st.columns(2, vertical_alignment="center")
        horizon = controls[0].segmented_control("Looking ahead", [TOMORROW, NEXT_WEEK], key="horizon",
                                                label_visibility="collapsed") or (NEXT_WEEK if len(weekly) else TOMORROW)
        if horizon == NEXT_WEEK and not len(weekly):
            horizon = TOMORROW
        mode = controls[1].segmented_control("Colour provinces by", [EXPECTED, VS_NORMAL], key="colour_by",
                                             label_visibility="collapsed") or EXPECTED
        if focus_province and st.button("Show all of South Africa", icon=":material/zoom_out_map:"):
            st.session_state.map_pick = {"all": True}          # applied at the top of the page, like a map click
            st.session_state.map_version += 1
            st.rerun()                                         # the whole page, so the dropdowns follow
        edges = shading_edges(mode, horizon)
        st.markdown(legend_html(edges, mode, horizon), unsafe_allow_html=True)

        forecast_today = horizon_frame(horizon)
        points = (forecast_today[forecast_today["date"] == today].join(unis, on="university_id")
                  .rename(columns={"lon_approx": "lon", "lat_approx": "lat"}))
        window = "tomorrow" if horizon == TOMORROW else "in the next 7 days"
        points["hover"] = [f"<b>{name} ({uid})</b><br>{h:.2f} protests expected {window}<br>{h / s:.2f}× normal for this time of year"
                           f"<br><span style='font-size:11px'>click to select this university</span>"
                           for name, uid, h, s in zip(points["name"], points["university_id"], points["expected"], points["normal"])]
        rings = pd.DataFrame(columns=["university_id", "lon", "lat", "hover"])
        if len(flagged_today):
            rings = (flagged_today.groupby("university_id").size().rename("n").reset_index().join(unis, on="university_id")
                     .rename(columns={"lon_approx": "lon", "lat_approx": "lat"}))
            rings["hover"] = [f"<b>{name}</b><br>{n} warning message{'s' if n != 1 else ''} logged today<br>"
                              f"<span style='font-size:11px'>see Early-warning messages</span>" for name, n in zip(rings["name"], rings["n"])]
        pins = pd.DataFrame(columns=["university_id", "lon", "lat", "hover", "size", "colour"])
        recent = (protests[(protests["event_start_date"] <= today) & (protests["event_start_date"] > today - pd.Timedelta(days=3))
                           & protests["university_id"].isin(scope_ids)] if len(protests) else protests)
        if len(recent):
            pins = (recent.groupby(["university_id", "event_start_date"]).agg(n=("event_id", "size"), destructive=("destructive", "sum"))
                    .reset_index().join(unis, on="university_id").rename(columns={"lon_approx": "lon", "lat_approx": "lat"}))
            pins["age"] = (today - pins["event_start_date"]).dt.days
            pins = pins.sort_values("age", ascending=False)                    # today's protests drawn on top
            pins["colour"] = ["rgba(239,64,54,1)" if a == 0 else "rgba(239,64,54,0.45)" for a in pins["age"]]
            pins["size"] = 13 + 3 * np.sqrt(pins["n"])
            pins["hover"] = [f"<b>{n} protest{'s' if n != 1 else ''} at {name}</b><br>started {d:%d %b}{' (today)' if a == 0 else ''}"
                             f"<br>{int(x)} destructive" for n, name, d, a, x in
                             zip(pins["n"], pins["name"], pins["event_start_date"], pins["age"], pins["destructive"])]
        fig = sa_map.figure(province_values(today, mode, horizon), edges, focus_province, points, rings, pins,
                            university if university != ALL_UNIVERSITIES else None)
        event = st.plotly_chart(fig, on_select="rerun", selection_mode="points", key=f"watch_map_{st.session_state.map_version}",
                                config={"displayModeBar": False, "scrollZoom": False})
        clicked = sa_map.click(event, fig)
        if clicked:                          # apply the click to the dropdowns (at the top of the page), then start a fresh map
            st.session_state.map_pick = clicked
            st.session_state.map_version += 1
            st.rerun()
        st.caption("Click a province to zoom in, or a university to select it; the dropdowns above follow your click. "
                   "Hover for the numbers. Universities are placed at their main campus.")

    # ---------- feed ----------
    with right, st.container(border=True, key="panel_watchlist"):
        show_watchlist(today, horizon)

    with st.container(border=True, key="panel_feed"):
        panel_heading(":material/campaign:", "Early-warning messages",
                      f"Student grievance reports, scored on the day they were logged. A warning means the model "
                      f"thinks a protest may follow within {window_days} days.")
        if not len(signals):
            art.pending("Early-warning messages", "grievance_signals (Model 2e)")
            return
        signal_score = round(100 * art.headline("signal_auc", 0))
        words_score = round(100 * art.headline("signal_words_auc", 0))
        st.markdown(f'<div class="chips"><span class="chip">scored on report history and details</span>'
                    f'<span class="chip">right {signal_score} times in 100</span>'
                    f'<span class="chip">wording alone: {words_score} in 100 (guessing: 50)</span></div>',
                    unsafe_allow_html=True, help=f"'Right {signal_score} times in 100': shown one message that was followed by a "
                    f"protest and one that wasn't, the model ranks the right one higher {signal_score} times in 100. "
                    f"Model: {art.headline('signal_model', '')} (AUC {art.headline('signal_auc', 0):.3f}).")
        protest_col, warning_col = st.columns(2, gap="medium")
        with protest_col:
            for row in started.head(3).itertuples():
                warn = sig_scope[(sig_scope["protest_event_id"] == row.event_id) & (sig_scope["date_reported"] < today)]
                if len(warn) and warn["flagged"].any():
                    first = warn[warn["flagged"]].iloc[0]
                    note = f"Warned <b>{(today - first['date_reported']).days} days earlier</b> by a {first['reporting_channel']} message"
                    st.toast(f"Protest at {row.university_id}: warned {(today - first['date_reported']).days} days ago", icon=":material/campaign:")
                elif len(warn):
                    note = (f"Its grievance was logged {(today - warn.iloc[0]['date_reported']).days} days earlier "
                            f"but was not flagged (risk score {warn.iloc[0]['risk']:.0%})")
                else:
                    note = "Its grievance was logged before the replay began, so the model never scored it"
                risk = f" · chance of damage (model): {row.escalation_risk:.0%}" if hasattr(row, "escalation_risk") else ""
                outcome = "turned destructive" if row.destructive == 1 else "stayed peaceful"
                st.markdown(f'<div class="card alert"><div class="meta"><span class="dot red"></span>Protest started · '
                            f'{row.university_id} · {row.primary_grievance}</div><div class="body">{note}</div>'
                            f'<div class="meta">{row.event_type}{risk} · outcome: {outcome}</div></div>', unsafe_allow_html=True)
            if not len(started):
                st.markdown('<div class="card calm"><div class="meta">No protest started on this day.</div></div>', unsafe_allow_html=True)
            if len(started) > 3:
                st.caption(f"…and {len(started) - 3} more protests started today")

        with warning_col:
            shown = flagged_today.sort_values("risk", ascending=False).head(2)
            if not len(shown):
                st.markdown(f'<div class="card calm"><div class="meta">No warning today '
                            f'({len(sig_today):,} grievance{"s" if len(sig_today) != 1 else ""} logged).</div></div>', unsafe_allow_html=True)
            for row in shown.to_dict("records"):
                chip_class, state = message_state(row, today)
                st.markdown(f'<div class="card flag"><div class="meta"><span class="ring"></span>Warning · {row["reporting_channel"]} · '
                            f'{row["university_id"]} · {row["campus_name"]}</div>'
                            f'<div class="body">“{row["grievance_description"]}”</div>'
                            f'<div class="chips"><span class="chip gold">protest risk {row["risk"]:.0%}</span><span class="chip">{row["category"]}</span>'
                            f'<span class="chip">{int(row["previous_reports_count"])} earlier reports</span></div>'
                            f'<div class="chips"><span class="chip {chip_class}">{state}</span></div></div>', unsafe_allow_html=True)
            if len(flagged_today) > 2:
                st.caption(f"…and {len(flagged_today) - 2} more warnings today")
        open_alerts = sig_scope[sig_scope["flagged"] & (sig_scope["date_reported"] < today)
                                & (sig_scope["date_reported"] > today - pd.Timedelta(days=window_days))]
        came_true = open_alerts[(open_alerts["protest_within_window"] == 1) & (open_alerts["protest_start"] <= today)]
        st.caption(f"Last {window_days} days: {len(open_alerts):,} warnings, {len(came_true):,} already followed by a protest. "
                   "Messages are grievance records from Sasria's data; the location is the campus they came from.")


def mode_now() -> str:
    return st.session_state.get("colour_by") or EXPECTED


fragment = st.fragment(run_every=1.3 if st.session_state.playing else None)(render)
fragment()

with st.expander("How to read this page"):
    st.markdown(f"""
- **This is a replay, not live data.** It starts on **{first_day:%d %b %Y}**, the first day the models had never seen.
  Every forecast on screen was made without knowing what happened next. Press **Play** to watch the days go by.
- **Pick a province or a university** at the top. The map zooms in, and every number on the page follows your choice.
- **Map colours** show how many protests the model expected the next day. Darker means more.
- **Red dots** are protests that actually started. **Gold rings** are campuses where a warning message was logged that day.
- **"Protest pressure"** compares the model's forecast with what is normal for that time of year.
  Above 1.00 means busier than usual for the season.
- **There are no arrows between campuses.** We tested whether one protest sets off others and found no sign of it.
  Protests come in waves that share a cause (such as registration season or funding delays). See *Does protest spread?*.
- **About the warnings:** the model looks at a grievance's history, mainly how often it was reported before.
  The wording of a message on its own tells us nothing, so it is shown for context only.
""")
    st.caption(f"For analysts: map and forecast line = Model 2b Hawkes next-day intensity (AUC {art.headline('early_warning_auc', float('nan')):.3f} "
               f"vs {art.headline('seasonal_auc', float('nan')):.3f} seasonal-only, unseen period). Warnings = Model 2e "
               f"({art.headline('signal_model', '')}, AUC {art.headline('signal_auc', float('nan')):.3f}; TF-IDF words only "
               f"{art.headline('signal_words_auc', float('nan')):.3f}). No contagion: Model 2c. Shading uses one fixed scale per mode "
               "(sixths of all province-days in the replay).")
footer(info["disclaimer"])
