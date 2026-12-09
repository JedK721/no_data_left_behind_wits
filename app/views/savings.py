"""Tab 2: Savings by action (notebook Model 1a, Bayesian network). Simple bars in rand: what each stakeholder action is
worth to Sasria per year nationally, with the notebook's 95% ranges."""
import plotly.graph_objects as go
import streamlit as st

from lib import artifacts as art
from lib.theme import INK, NB_SAGE, SERIES_GREEN, SERIES_RED, footer, kpi_card, kpi_row, page_header, panel_heading

page_header("Savings by action", "What each action before a protest is worth, in rand per year across all universities")
art.contract_warning()
info = art.manifest()

if not art.has("bn_scenarios"):
    art.pending("Savings by action", "scenario_table (Model 1a)")
    footer(info["disclaimer"])
    st.stop()

table = art.table("bn_scenarios").set_index("index")
saving = table["national saving per year (R m)"]
low = table["saving 95% low"] if "saving 95% low" in table.columns else None
high = table["saving 95% high"] if "saving 95% high" in table.columns else None
loss_col = next((c for c in table.columns if c.startswith("insured loss per protest")), None)
meta = art.json_file("bn_meta") if art.has("bn_meta.json") else {}
status_quo = "Status quo (what happened)"
PLAIN = {"No engagement anywhere": "Nobody engages before protests",
         "Engage every grievance before a protest": "Engage every grievance first",
         "Mediate every grievance before a protest": "Mediate every grievance",
         "Cut funding delays to 'Short' everywhere": "Pay funding on time (short delays)",
         "Resolve repeat grievances (all 'New')": "Resolve grievances the first time",
         "Combined: mediate + short delays + no repeats": "All three together (upper bound)"}

# ---------- headline numbers ----------
cards = []
if "P(destructive)" in table.columns:
    cards.append(kpi_card("Protests that turn destructive", f"{table.loc[status_quo, 'P(destructive)']:.0%}", "today, if nothing changes",
                          help="Share of protests that cause damage as things stand (Model 1a)."))
mediate = "Mediate every grievance before a protest"
if mediate in saving.index:
    band = f"95% range R{low[mediate]:,.0f}m – R{high[mediate]:,.0f}m" if low is not None else "per year, nationally"
    cards.append(kpi_card("Mediate every grievance", f"R{saving[mediate]:,.0f}m a year", band,
                          help="Saving if every grievance is mediated before a protest, compared with what happened."))
best_single = saving.drop([status_quo, "Combined: mediate + short delays + no repeats"], errors="ignore").idxmax()
cards.append(kpi_card("Best single action", PLAIN.get(best_single, best_single), f"R{saving[best_single]:,.0f}m a year",
                      help="The largest saving from one action on its own."))
kpi_row(cards)

def rand(value: float) -> str:
    return f"−R{abs(value):,.0f}m" if value < 0 else f"R{value:,.0f}m"


# ---------- who does what (the notebook's Part 5, "Sasria Verdict"; rand figures from Model 1a's export) ----------
WHO = [("Universities + SRCs", "Mediate every grievance before it becomes a protest", "Mediate every grievance before a protest"),
       ("University management", "Engage students early on every grievance", "Engage every grievance before a protest"),
       ("Universities + DHET", "Close repeat grievances instead of re-opening them", "Resolve repeat grievances (all 'New')"),
       ("NSFAS + DHET", "Keep funding delays short, especially before registration", "Cut funding delays to 'Short' everywhere")]
with st.container(border=True, key="panel_who"):
    panel_heading(":material/groups:", "Who does what", "Ranked by what each action saves per year nationally (Model 1a, 2025 rand).")
    rows = []
    for rank, (who, action, scenario) in enumerate(WHO, start=1):
        if scenario in saving.index:
            sure = "" if low is None else ("clear" if low[scenario] > 0 else "less certain")
            rows.append({"rank": rank, "who": who, "action": action, "saving": saving[scenario],
                         "range": f"{rand(low[scenario])} to {rand(high[scenario])}" if low is not None else "", "how sure": sure})
    rows.append({"rank": len(rows) + 1, "who": "Sasria", "action": "Time engagement with the next-wave alert; reward early engagement",
                 "saving": float("nan"), "range": "see Next wave, Pricing", "how sure": ""})
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "rank": st.column_config.NumberColumn("#", width="small"), "who": st.column_config.TextColumn("Who", width="medium"),
        "action": st.column_config.TextColumn("Action", width="large"),
        "saving": st.column_config.NumberColumn("Saving a year", format="R%.0fm"),
        "range": st.column_config.TextColumn("Likely range (95%)"),
        "how sure": st.column_config.TextColumn("How sure", help="Less certain: the 95% range includes zero.")})
    if "No engagement anywhere" in saving.index:
        st.caption(f"Stopping engagement is costly: with no engagement anywhere, losses would be about R{-saving['No engagement anywhere']:,.0f}m "
                   "a year higher.")

# ---------- the bars ----------
with st.container(border=True, key="panel_savings"):
    panel_heading(":material/savings:", "Rand saved per year, by action",
                  "Compared with what happened. Bars: the best estimate. Thin lines: the 95% range. Red: an action that costs money.")
    bars = saving.drop(status_quo, errors="ignore").sort_values()
    colours = [SERIES_RED if v < 0 else NB_SAGE if name.startswith("Combined") else SERIES_GREEN for name, v in bars.items()]
    error = dict(type="data", symmetric=False, array=(high[bars.index] - bars).clip(lower=0), arrayminus=(bars - low[bars.index]).clip(lower=0),
                 color="#6E6E69", thickness=1.4) if low is not None else None
    labels = [PLAIN.get(n, n) for n in bars.index]
    fig = go.Figure(go.Bar(x=bars, y=labels, orientation="h", marker_color=colours, error_x=error,
                           hovertemplate="%{y}<br>R%{x:,.0f}m a year<extra></extra>"))
    span = (high.max() if high is not None else bars.max()) - (low.min() if low is not None else bars.min())
    for name, label, value in zip(bars.index, labels, bars):          # the rand label sits beyond the range line, never on it
        end = (high[name] if value >= 0 else low[name]) if low is not None else value
        fig.add_annotation(x=end, y=label, text=f"<b>{'−' if value < 0 else ''}R{abs(value):,.0f}m</b>", showarrow=False, xanchor="left" if value >= 0 else "right",
                           xshift=8 if value >= 0 else -8, font=dict(size=13, color=INK))
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_xaxes(range=[(low.min() if low is not None else bars.min()) - 0.18 * span, (high.max() if high is not None else bars.max()) + 0.15 * span])
    fig.update_layout(height=420, margin=dict(l=10, r=70, t=10, b=10), xaxis_title="saving per year (R million, 2025 rand)")
    st.plotly_chart(fig, config={"displayModeBar": False})
    combined = meta.get("combined_support")
    st.caption("From Model 1a (Bayesian network fitted on 2011–2023). It applies each action to every protest and keeps everything "
               "else as it was. Read the savings as the size of the prize, not a guarantee."
               + (f" 'All three together' rests on only {combined} training protests that had all three, so treat it as an upper bound."
                  if combined else ""))

with st.container(border=True, key="panel_savings_table"):
    panel_heading(":material/table:", "The numbers", "Chance of damage and insured loss per protest under each action (2025 rand).")
    show = table.rename(index=PLAIN).rename_axis("action").reset_index()
    show["action"] = show["action"].replace({status_quo: "Today (nothing changes)"})
    config = {"action": st.column_config.TextColumn("Action", width="medium"),
              "P(destructive)": st.column_config.NumberColumn("Chance of damage", format="percent"),
              "P(severe)": st.column_config.NumberColumn("Chance of severe damage", format="percent"),
              "national saving per year (R m)": st.column_config.NumberColumn("Saving a year", format="R%.0fm"),
              "saving 95% low": st.column_config.NumberColumn("Likely at least", format="R%.0fm"),
              "saving 95% high": st.column_config.NumberColumn("Likely at most", format="R%.0fm")}
    if loss_col:
        show[loss_col] = show[loss_col] / 1e6
        config[loss_col] = st.column_config.NumberColumn("Insured loss per protest", format="R%.2fm")
    st.dataframe(show, hide_index=True, width="stretch", column_config=config)
st.caption("Try your own mix of actions under Act → What if?.")
footer(info["disclaimer"])
