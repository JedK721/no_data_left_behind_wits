"""Module 4 (submission): Stakeholder playbook. Who does what, and when, from grievance to after damage. Every action is
tied to a finding, and every number is read from the notebook's exports (missing ones show as "waiting for the notebook")."""
import streamlit as st

from lib import artifacts as art
from lib.theme import footer, page_header, page_link, panel_heading

page_header("Stakeholder playbook", "Who does what, and when: from the first grievance to the day after damage")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})

st.markdown('<div class="card calm"><b>Rights first.</b> Protest is protected by Section 17 of the Constitution (the right to '
            'assemble, demonstrate and picket peacefully and unarmed). An early-warning alert is a reason to <b>talk sooner</b>, never a '
            'reason for pre-emptive security deployment, which can itself turn a peaceful protest destructive.</div>',
            unsafe_allow_html=True)


# ---------- the numbers each action rests on (None when not exported yet) ----------
def table_value(name, getter):
    try:
        return getter(art.table(name)) if art.has(name) else None
    except (KeyError, IndexError, ValueError):
        return None


engage = table_value("fig12_engagement_damage", lambda t: t[t["action"].str.startswith("Engagement")].set_index("held")["damage_rate"])
mediate = table_value("fig12_engagement_damage", lambda t: t[t["action"].str.startswith("Mediation")].set_index("held")["damage_rate"])
signals_base = table_value("grievance_signals", lambda t: t["protest_within_window"].mean())
channels = table_value("fig15_awareness", lambda t: t.set_index("measure")["percent"].filter(like="Grievance").iloc[0])
sasria_role = table_value("fig15_awareness", lambda t: t.set_index("measure")["percent"].filter(like="Role").iloc[0])
severe = table_value("fig14_recovery", lambda t: t.set_index("damage_severity_clean").loc["Severe"])
price_cut = table_value("risk_price_engagement", lambda t: t["price cut"].median())
teaching_share = table_value("fig13_assets", lambda t: t.loc[t.iloc[:, 0].isin(["Buildings", "Equipment"]), "incident_count"].sum()
                             / t["incident_count"].sum())


def number(value, pattern):
    return pattern.format(value) if value is not None else "waiting for the notebook"


STAGES = [
    ("1 · A grievance is logged", ":material/edit_note:", [
        ("Students and SRC", "Report through the official channels, and report again if nothing happens.",
         f"Only {number(channels, '{:.0f}%')} of students know the grievance channels (Figure 12).", "Fig 12"),
        ("University management", "Acknowledge every collective grievance, and treat repeat reports as the warning sign.",
         f"Flagged grievances (mostly repeat reports) were followed by a protest {number(h.get('signal_precision'), '{:.0%}')} of the time, "
         f"against {number(signals_base, '{:.0%}')} for any grievance. The wording alone predicts nothing.", "Model 2e"),
        ("Sasria", "Watch the national protest pressure on the Early-warning watchlist.",
         f"Protests come in national hot periods of about {number(h.get('hot_period_days'), '{:.0f}')} days; a shared cause, not contagion.",
         "Model 2a, 1F"),
    ]),
    ("2 · Warning signs: a campus is on the watchlist", ":material/notifications_active:", [
        ("Students and SRC", "Take up the invitation to dialogue; bring the grievance history.",
         f"Damage followed {number(engage['No'] if engage is not None else None, '{:.0%}')} of protests without prior engagement and "
         f"{number(engage['Yes'] if engage is not None else None, '{:.0%}')} with it (Figure 9).", "Fig 9"),
        ("University management", "Meet students before the protest. Engagement is the action with the clearest effect.",
         f"Engaging first changes the chance of damage by {number(h.get('engagement_effect_pp'), '{:+.1f}')} percentage points, "
         "the largest clear effect of any condition tested.", "Model 3b"),
        ("Sasria", "Tell the university's risk manager when a campus enters the top of the watchlist for the next 7 days.",
         f"The 7-day forecast is right {number(h.get('week_auc') and round(100 * h['week_auc']), '{} in 100')} times "
         f"(season alone: {number(h.get('week_seasonal_auc') and round(100 * h['week_seasonal_auc']), '{}')}).", "Model 2d"),
    ]),
    ("3 · A protest starts", ":material/campaign:", [
        ("Students and SRC", "Keep the protest peaceful; join mediation when it is offered.",
         "A protest that stays peaceful keeps teaching going and avoids the recovery costs in step 4.", "Fig 11"),
        ("University management", "Mediate rather than escalate security.",
         f"Damage: {number(mediate['No'] if mediate is not None else None, '{:.0%}')} without mediation, "
         f"{number(mediate['Yes'] if mediate is not None else None, '{:.0%}')} with it. Mediating every grievance is worth about "
         f"R{number(h.get('mediation_saving_rm'), '{:,.0f}')}m a year nationally (upper-bound scenario).", "Fig 9, Model 1a"),
        ("Sasria", "Be ready for claims at campuses with an active protest; capital for a bad year is on Capital at risk.",
         f"A protest that turns destructive costs about R{number(h.get('cost_per_destructive_protest_r') and h['cost_per_destructive_protest_r'] / 1e6, '{:,.1f}')}m "
         "in insured loss on average (2025 rand).", "Model 1a"),
    ]),
    ("4 · After damage", ":material/construction:", [
        ("Students and SRC", "Help keep teaching going: support the move to online or alternative venues.",
         f"Severe damage takes about {number(severe['mean_days'] if severe is not None else None, '{:.0f}')} days to recover from; "
         f"{number(severe['alt_learning_pct'] if severe is not None else None, '{:.0f}%')} of those campuses moved teaching online.", "Fig 11"),
        ("University management", "Restore teaching-critical assets first: academic buildings and teaching equipment.",
         f"They are {number(teaching_share, '{:.0%}')} of damaged assets and stop teaching when lost.", "Fig 10"),
        ("Sasria", "Reward early engagement in pricing (see Pricing for Sasria).",
         f"Engaging every grievance first would cut a typical university's risk price by about {number(price_cut, '{:.0%}')}.", "Model 1d"),
    ]),
]

for stage, icon, actions in STAGES:
    with st.container(border=True, key=f"panel_stage_{stage[0]}"):
        panel_heading(icon, stage)
        columns = st.columns(3, gap="medium")
        for column, (who, action, why, source) in zip(columns, actions):
            column.markdown(f'<div class="card"><div class="meta"><b>{who}</b></div><div class="body"><b>{action}</b></div>'
                            f'<div class="meta">Why: {why}</div><div class="chips"><span class="chip">{source}</span></div></div>',
                            unsafe_allow_html=True)
st.caption(f"Students who attended an awareness campaign were much more likely to know Sasria's role (see What a protest costs). "
           f"Today only {number(sasria_role, '{:.0f}%')} of students know Sasria pays for campus repairs (Figure 12).")
st.markdown("#### Sasria's three numbers behind this playbook")
links = st.columns(4)
page_link(links[0], "views/savings.py", "Savings by action", ":material/savings:", "What each action is worth per year (Model 1a)")
page_link(links[1], "views/capital.py", "Capital at risk", ":material/account_balance:", "The 1-in-200 year (Model 1b)")
page_link(links[2], "views/pricing.py", "Pricing for Sasria", ":material/sell:", "Price now vs with early engagement (Model 1d)")
page_link(links[3], "views/watch.py", "Early-warning watchlist", ":material/notifications_active:", "Who to engage this week")
footer(info["disclaimer"])
