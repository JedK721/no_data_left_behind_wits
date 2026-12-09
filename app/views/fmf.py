"""Tab 1: The #FeesMustFall wave (notebook Figure 4), interactive. Real protest episodes, Oct 2015 - Nov 2016, one lane
per university, with the national triggers. Hot periods are shaded where several universities start protesting within
the hot-period length that Model 2a estimates (about a week): national hot periods, visible at a glance."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib import research
from lib.theme import NB_GREEN, SERIES_GREEN, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("The #FeesMustFall wave", "October 2015 to November 2016: real protests at South African universities, and the national hot periods they came in")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})

if not art.has("episodes_real"):
    art.pending("The #FeesMustFall wave", "episodes_real and national_triggers (EXPORT cell, episodes block)")
    footer(info["disclaimer"])
    st.stop()

start = pd.Timestamp(h.get("fmf_start", "2015-10-01"))
end = pd.Timestamp(h.get("fmf_end", "2016-11-30"))
hot_days = float(h.get("hot_period_days", 7))
episodes = art.table("episodes_real")
episodes["onset"] = pd.to_datetime(episodes["onset"])
wave = episodes[episodes["onset"].between(start, end)].copy()
triggers = art.table("national_triggers") if art.has("national_triggers") else pd.DataFrame(columns=["date", "description"])
triggers = triggers[pd.to_datetime(triggers["date"]).between(start, end)].copy()
triggers["date"] = pd.to_datetime(triggers["date"])
unis = art.table("universities").set_index("university_id") if art.has("universities") else pd.DataFrame()


def outcome(value) -> str:
    if pd.isna(value):
        return "Unknown"
    return "Destructive" if bool(value) else "Not destructive"


wave["outcome"] = wave["destructive"].map(outcome) if "destructive" in wave.columns else "Unknown"
if "province" in wave.columns:
    wave["province"] = wave["province"].astype(str).replace({"nan": "", "<NA>": "", "None": ""})
else:
    wave["province"] = wave["university_id"].map(unis["province"]).astype(str) if len(unis) else ""
wave["university_id"] = wave["university_id"].astype(str)

# ---------- hot periods: runs of onsets no more than one hot-period length apart, involving 3+ universities ----------
ordered = wave.sort_values("onset")
run_id = (ordered["onset"].diff().dt.days.fillna(0) > hot_days).cumsum()
bursts = []
for _, run in ordered.groupby(run_id):
    if run["university_id"].nunique() >= 3:
        bursts.append({"from": run["onset"].min(), "to": run["onset"].max(), "universities": run["university_id"].nunique(),
                       "provinces": run["province"].nunique(), "protests": len(run),
                       "destructive": int((run["outcome"] == "Destructive").sum())})
bursts = pd.DataFrame(bursts)

research.show(key="panel_research_fmf")

# ---------- headline numbers ----------
cards = [kpi_card("Protests in the wave", f"{len(wave)}", f"at {wave['university_id'].nunique()} universities in {wave['province'].nunique()} provinces",
                  help="Real protest episodes with a start date between these two dates (the notebook's team episode log).")]
if len(bursts):
    biggest = bursts.sort_values(["universities", "protests"], ascending=False).iloc[0]
    days = (biggest["to"] - biggest["from"]).days + 1
    cards.append(kpi_card("Biggest hot period", f"{biggest['universities']} universities",
                          f"in {biggest['provinces']} provinces within {days} days ({biggest['from']:%d %b}–{biggest['to']:%d %b %Y})",
                          help=f"Universities that started protesting no more than {hot_days:.0f} days apart (the hot-period length Model 2a found)."))
    cards.append(kpi_card("Hot periods in the wave", f"{len(bursts)}", f"{int(bursts['protests'].sum())} of {len(wave)} protests fall inside one",
                          help="Bursts where 3 or more universities started within one hot-period length of each other."))
cards.append(kpi_card("Turned destructive", f"{(wave['outcome'] == 'Destructive').sum()} of {len(wave)}",
                      f"{(wave['outcome'] == 'Destructive').mean():.0%} of the wave's protests",
                      help="Episodes in the log recorded as causing damage."))
kpi_row(cards)

# ---------- the wave ----------
with st.container(border=True, key="panel_wave"):
    panel_heading(":material/timeline:", "Protests came in national bursts, not one spreading chain",
                  "One row per university, grouped by province. Each dot is a protest starting; hollow dots: only the first reported "
                  "damage date is known. Gold bands: national hot periods. Dashed lines: national events.")
    lanes = wave[["university_id", "province"]].drop_duplicates().sort_values(["province", "university_id"])
    lane_label = [f"{u} ({p})" if p else u for u, p in zip(lanes["university_id"], lanes["province"])]
    order = dict(zip(lanes["university_id"], lane_label))
    fig = go.Figure()
    for first, last in (zip(bursts["from"], bursts["to"]) if len(bursts) else []):
        fig.add_vrect(x0=first - pd.Timedelta(days=1.5), x1=last + pd.Timedelta(days=1.5),
                      fillcolor="#FDE9B0", opacity=0.75, line_width=0, layer="below")
    colours = {"Destructive": SERIES_RED, "Not destructive": SERIES_GREEN, "Unknown": "#9C9C96"}
    exact = wave["exact_date"].astype(bool) if "exact_date" in wave.columns else pd.Series(True, index=wave.index)
    for label, colour in colours.items():
        for is_exact in (True, False):
            part = wave[(wave["outcome"] == label) & (exact == is_exact)]
            if not len(part):
                continue
            name_of = (lambda u: unis.loc[u, "name"] if len(unis) and u in unis.index else u)
            fig.add_trace(go.Scatter(
                x=part["onset"], y=part["university_id"].map(order), mode="markers",
                name=label + ("" if is_exact else " (damage date only)"), showlegend=is_exact or label == "Destructive",
                marker=dict(size=12, color=colour if is_exact else "white", line=dict(color=colour, width=2)),
                hovertemplate=[f"<b>{name_of(u)}</b><br>{d:%d %b %Y}<br>{label}" + ("" if is_exact else "<br>first reported damage date")
                               + "<extra></extra>" for u, d in zip(part["university_id"], part["onset"])]))
    for k, t in enumerate(triggers.itertuples(), start=1):
        fig.add_vline(x=t.date, line_color=NB_GREEN, line_dash="dash", line_width=1.4)
        fig.add_annotation(x=t.date, y=1.0, yref="paper", text=f"<b>{k}</b>", showarrow=False, yshift=10,
                           font=dict(color=NB_GREEN, size=13))
    fig.update_layout(height=max(420, 30 * len(lanes) + 120), margin=dict(l=10, r=20, t=30, b=10),
                      yaxis=dict(categoryorder="array", categoryarray=list(order.values())[::-1], title=None),
                      xaxis=dict(range=[start, end], dtick="M2", tickformat="%b %Y"), legend=dict(y=-0.12))
    st.plotly_chart(fig, config={"displayModeBar": False})
    if len(triggers):
        st.markdown("".join(f'<div class="model-line"><span class="chip">{k}</span> {t.date:%d %b %Y}: {t.description}</div>'
                            for k, t in enumerate(triggers.itertuples(), start=1)), unsafe_allow_html=True)

left, right = st.columns([1.2, 1], gap="medium")
with left, st.container(border=True, key="panel_bursts"):
    panel_heading(":material/local_fire_department:", "The hot periods",
                  f"Bursts where 3 or more universities started protesting within {hot_days:.0f} days of each other.")
    if len(bursts):
        table = bursts.assign(dates=[f"{a:%d %b %Y} – {b:%d %b %Y}" for a, b in zip(bursts["from"], bursts["to"])])
        st.dataframe(table[["dates", "universities", "provinces", "protests", "destructive"]], hide_index=True)
    else:
        st.caption("No burst of 3 or more universities in this window.")
with right, st.container(border=True, key="panel_meaning"):
    panel_heading(":material/lightbulb:", "What it means")
    first_trigger = triggers["date"].min() if len(triggers) else None
    lines = []
    if first_trigger is not None:
        before = wave[wave["onset"] < first_trigger]["university_id"].nunique()
        if before:
            event = triggers.sort_values("date").iloc[0]
            lines.append(f"**{before} universities** had already started protesting before the first national event in the log "
                         f"({event['date']:%d %b %Y}: {event['description']}), so that event cannot have started the wave.")
    lines.append(f"Protests arrive in **national hot periods**: many campuses at once, in different provinces. Model 2a puts a hot "
                 f"period at about **{hot_days:.0f} days**.")
    lines.append("Model 2c tested whether one protest sets off the next: it found **no contagion**. Campuses share a cause "
                 "(fees, funding), so they move together.")
    lines.append("For Sasria this means watching the **national** pressure, not single campuses: see the Next wave tab.")
    st.markdown("\n".join(f"- {line}" for line in lines))
st.caption("Real data: the team's episode log and dated national events (notebook Figure 4). Episode dates can be imprecise; "
           "hollow dots mark episodes known only from their first reported damage date.")
footer(info["disclaimer"])
