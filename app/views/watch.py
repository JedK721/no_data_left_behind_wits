"""Protest Watch: replay of the unseen test period, day by day.

Map = MODEL 1D next-day protest forecast (Hawkes) + protests that actually started (red dots).
Feed = MODEL 8 grievance signals: messages flagged on the day they were sent, then marked "came true" / "false alarm".
Filters: province, then university (the list follows the province). Universities sit in the province of their main campus.
"""
import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import sa_map
from lib.theme import HEAT_RAMP, INK, REFERENCE_GREY, SERIES_GREEN, footer, kpi_card, kpi_row, page_header, panel_heading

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
days = pd.DatetimeIndex(sorted(daily["date"].unique()))
first_day, last_day = days.min().date(), days.max().date()
window_days = int(art.headline("signal_window_days", 30))
ALL_PROVINCES, ALL_UNIVERSITIES = "All provinces", "All universities"
EXPECTED, VS_NORMAL = "Expected protests", "Compared with normal"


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
@st.cache_data(show_spinner=False)
def shading_edges(mode: str) -> np.ndarray:
    """One fixed colour scale per mode, from every province on every day of the replay."""
    by_day = daily.join(unis["province"], on="university_id").groupby(["date", "province"], observed=True)[
        ["expected_hawkes", "expected_seasonal"]].sum()
    values = by_day["expected_hawkes"] if mode == EXPECTED else by_day["expected_hawkes"] / by_day["expected_seasonal"]
    return np.quantile(values, np.linspace(0, 1, len(HEAT_RAMP) + 1)[1:-1])


def province_values(day_frame: pd.DataFrame, mode: str) -> pd.DataFrame:
    """Per province: the value that sets its colour, and two hover lines."""
    by_province = day_frame.join(unis["province"], on="university_id").groupby("province", observed=True)[
        ["expected_hawkes", "expected_seasonal"]].sum()
    ratio = by_province["expected_hawkes"] / by_province["expected_seasonal"]
    return pd.DataFrame({"value": by_province["expected_hawkes"] if mode == EXPECTED else ratio,
                         "line1": [f"{v:.2f} protests expected tomorrow" for v in by_province["expected_hawkes"]],
                         "line2": [f"{r:.2f}× normal for this time of year" for r in ratio]}, index=by_province.index)


def legend_html(edges: np.ndarray, mode: str) -> str:
    fmt = (lambda v: f"{v:.2f}") if mode == EXPECTED else (lambda v: f"{v:.2f}×")
    bounds = [None, *edges, None]
    steps = []
    for colour, lo, hi in zip(HEAT_RAMP, bounds[:-1], bounds[1:]):
        text = f"under {fmt(hi)}" if lo is None else (f"{fmt(lo)} or more" if hi is None else f"{fmt(lo)}–{fmt(hi)}")
        steps.append(f'<span class="key"><span class="swatch" style="background:{colour}"></span>{text}</span>')
    what = "Protests expected tomorrow in each province" if mode == EXPECTED else "Tomorrow's forecast compared with normal for the season (1.00× = normal)"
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
weekly = art.table("hawkes_week") if art.has("hawkes_week") else pd.DataFrame()
destructive_share = (art.table("university_destructive_share").set_index("university_id")["destructive_share"]
                     if art.has("university_destructive_share") else pd.Series(dtype=float))
cost_per_destructive = art.headline("cost_per_destructive_protest_r")
TOMORROW, NEXT_WEEK = "Tomorrow", "Next 7 days"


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
                              [f"Engage {n} open grievance{'s' if n != 1 else ''} now" for n in rows["warnings"]],
                              np.where((rows["level"] == "High") | pressure_high, "Talk with students and SRC", "Keep monitoring"))
    return rows.sort_values("at stake" if cost_per_destructive else "chance", ascending=False)


def show_watchlist(today: pd.Timestamp):
    with st.container(border=True, key="panel_watchlist"):
        heading, choice = st.columns([3, 1.2], vertical_alignment="center")
        with heading:
            panel_heading(":material/notifications_active:", f"Watchlist: who needs attention ({scope_name})",
                          "Ranked by the insured loss at stake. Each row says why, and what to do first. Engagement, not security.")
        horizon = choice.segmented_control("Looking ahead", [TOMORROW, NEXT_WEEK], default=NEXT_WEEK if len(weekly) else TOMORROW,
                                           key="horizon", label_visibility="collapsed") or TOMORROW
        if horizon == NEXT_WEEK and not len(weekly):
            art.pending("7-day watchlist", "hawkes_week (MODEL 1G)")
            horizon = TOMORROW
        rows = watchlist_rows(today, horizon).loc[lambda r: r.index.isin(scope_ids)]
        shown = rows if len(scope_ids) <= 7 else rows.head(8)
        window = "tomorrow" if horizon == TOMORROW else "in the next 7 days"
        st.dataframe(shown, hide_index=True, width="stretch", column_order=["level", "university", "name", "chance", "vs normal", "warnings", "at stake", "action"],
                     column_config={
                         "level": st.column_config.TextColumn("Level", help="High: among the riskiest 10% of the whole replay. Watch: the next 20%."),
                         "university": st.column_config.TextColumn("Code", width="small"),
                         "name": st.column_config.TextColumn("University", width="medium"),
                         "chance": st.column_config.ProgressColumn(f"Chance of a protest {window}", format="%.0f%%", min_value=0, max_value=100,
                                                                   help="1 − e^(−expected protests). MODEL 1D (tomorrow) or 1G (7 days)."),
                         "vs normal": st.column_config.NumberColumn("vs normal for the season", format="%.2f×"),
                         "warnings": st.column_config.NumberColumn("Open warnings", help=f"Flagged grievances from the last {window_days} days with no protest yet (MODEL 8)."),
                         "at stake": st.column_config.NumberColumn("Insured loss at stake", format="R%.1fm",
                                                                   help="Expected protests × the university's share that turn destructive × average insured loss "
                                                                        "of a destructive protest (MODEL 4, 2025 rand)."),
                         "action": st.column_config.TextColumn("First action", width="medium"),
                     })
        quality = []
        if art.headline("early_warning_auc"):
            quality.append(f"tomorrow: right {round(100 * art.headline('early_warning_auc'))} times in 100 "
                           f"(season alone {round(100 * art.headline('seasonal_auc'))})")
        if art.headline("week_auc"):
            quality.append(f"next 7 days: right {round(100 * art.headline('week_auc'))} in 100 "
                           f"(season alone {round(100 * art.headline('week_seasonal_auc'))})")
        note = ("How good is this list, on days the models never saw? " + "; ".join(quality) + ". ") if quality else ""
        if len(rows) > len(shown):
            note += f"{len(rows) - len(shown)} more universities not shown (pick a province to see them all). "
        st.caption(note + "Actions follow the Stakeholder playbook. An alert is a reason to talk sooner, never for pre-emptive "
                          "security (Constitution s.17).")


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
    k.append(kpi_card("Protest pressure", f"{heat:.2f}×",
        "hot period: one of the busiest 20% of days" if heat >= heat_threshold else "1.00 = normal for this time of year",
        help=f"Tomorrow's forecast for {scope_name} divided by what is normal for the season. 1.20× means 20% busier than usual."))
    k.append(kpi_card("Expected protests tomorrow", f"{day_view['expected_hawkes'].sum():.1f}", f"forecast for {scope_name}",
        help="How many protests the model expected the next day, using only protests it had already seen."))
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
        k.append(kpi_card("Warnings that came true", "—", "waiting for the notebook (MODEL 8)"))

    kpi_row(k)
    show_watchlist(today)

    left, right = st.columns([1.75, 1], gap="medium")
    # ---------- map (adapted from the majorities-at-risk dashboard) ----------
    with left, st.container(border=True, key="panel_map"):
        panel_heading(":material/map:", "Where protests are expected tomorrow",
                      f"Showing {scope_name}. Darker provinces: more protests expected." if mode_now() == EXPECTED
                      else f"Showing {scope_name}. Darker provinces: busier than normal for the season.")
        controls = st.columns([2.2, 1], vertical_alignment="center")
        mode = controls[0].segmented_control("Colour provinces by", [EXPECTED, VS_NORMAL], key="colour_by",
                                             label_visibility="collapsed") or EXPECTED
        if focus_province and controls[1].button("Show all of South Africa", icon=":material/zoom_out_map:", width="stretch"):
            st.session_state.map_pick = {"all": True}          # applied at the top of the page, like a map click
            st.session_state.map_version += 1
            st.rerun()                                         # the whole page, so the dropdowns follow
        edges = shading_edges(mode)
        st.markdown(legend_html(edges, mode), unsafe_allow_html=True)

        points = day_frame.join(unis, on="university_id").rename(columns={"lon_approx": "lon", "lat_approx": "lat"})
        points["hover"] = [f"<b>{name} ({uid})</b><br>{h:.2f} protests expected tomorrow<br>{h / s:.2f}× normal for this time of year"
                           f"<br><span style='font-size:11px'>click to select this university</span>"
                           for name, uid, h, s in zip(points["name"], points["university_id"], points["expected_hawkes"],
                                                      points["expected_seasonal"])]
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
        fig = sa_map.figure(province_values(day_frame, mode), edges, focus_province, points, rings, pins,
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
    with right, st.container(border=True, key="panel_feed"):
        panel_heading(":material/campaign:", "Early-warning messages",
                      f"Student grievance reports, scored on the day they were logged. A warning means the model "
                      f"thinks a protest may follow within {window_days} days.")
        if not len(signals):
            art.pending("Early-warning messages", "grievance_signals (MODEL 8)")
            return
        signal_score = round(100 * art.headline("signal_auc", 0))
        words_score = round(100 * art.headline("signal_words_auc", 0))
        st.markdown(f'<div class="chips"><span class="chip">scored on report history and details</span>'
                    f'<span class="chip">right {signal_score} times in 100</span>'
                    f'<span class="chip">wording alone: {words_score} in 100 (guessing: 50)</span></div>',
                    unsafe_allow_html=True, help=f"'Right {signal_score} times in 100': shown one message that was followed by a "
                    f"protest and one that wasn't, the model ranks the right one higher {signal_score} times in 100. "
                    f"Model: {art.headline('signal_model', '')} (AUC {art.headline('signal_auc', 0):.3f}).")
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
        if len(started) > 3:
            st.caption(f"…and {len(started) - 3} more protests started today")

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
                   "Messages are simulated grievance records from the competition data; the location is the campus they came from.")

    # ---------- forecast vs what happened ----------
    with st.container(border=True, key="panel_trend"):
        panel_heading(":material/show_chart:", f"Protests per day in {scope_name}: forecast vs what happened",
                      "Green: the model's forecast, made the day before. Grey dashes: normal for the season. "
                      "Pink bars: protests that actually started. The black line marks the replay date.")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=series.index, y=series["observed"], name="Protests that day", marker_color="rgba(229,57,46,0.30)"))
        fig.add_trace(go.Scatter(x=series.index, y=series["expected_seasonal"], name="Normal for the season",
                                 line=dict(color=REFERENCE_GREY, width=1.5, dash="dash")))
        fig.add_trace(go.Scatter(x=series.index, y=series["expected_hawkes"], name="Model's forecast (made the day before)",
                                 line=dict(color=SERIES_GREEN, width=2)))
        fig.add_vline(x=today, line_color=INK, line_width=1.2)
        fig.update_layout(height=280, hovermode="x unified", bargap=0, margin=dict(t=10, b=10), yaxis_title="protests per day")
        st.plotly_chart(fig, config={"displayModeBar": False})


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
    st.caption(f"For analysts: map and forecast line = MODEL 1D Hawkes next-day intensity (AUC {art.headline('early_warning_auc', float('nan')):.3f} "
               f"vs {art.headline('seasonal_auc', float('nan')):.3f} seasonal-only, unseen period). Warnings = MODEL 8 "
               f"({art.headline('signal_model', '')}, AUC {art.headline('signal_auc', float('nan')):.3f}; TF-IDF words only "
               f"{art.headline('signal_words_auc', float('nan')):.3f}). No contagion: MODEL 1F. Shading uses one fixed scale per mode "
               "(sixths of all province-days in the replay).")
footer(info["disclaimer"])
