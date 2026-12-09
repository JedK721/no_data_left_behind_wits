"""What the models tell Sasria: one business question per model, the answer (with the notebook's number), what to do, and
how sure we are, in plain words. Charts and technical scores sit in fold-outs for anyone who wants them."""
import re

import pandas as pd
import streamlit as st

from lib import artifacts as art
from lib import figures
from lib import research
from lib.theme import footer, page_header, page_link, panel_heading

page_header("What the models tell Sasria", "Each model answers one business question: here is the answer, and what to do about it")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})


def num(key, pattern, default="—"):
    value = h.get(key)
    return pattern.format(value) if value is not None else default


def table_value(name, getter, default=None):
    try:
        return getter(art.table(name)) if art.has(name) else default
    except (KeyError, IndexError, ValueError):
        return default


mediation = table_value("bn_scenarios", lambda t: t.set_index("index").loc["Mediate every grievance before a protest"])
price_cut = table_value("risk_price_engagement", lambda t: t["price cut"].median())
engagement = abs(h["engagement_effect_pp"]) if "engagement_effect_pp" in h else None

# (models, question, answer, what to do, how sure, link page, link label, notebook figures)
CARDS = [
    ("1a", "Which actions prevent the most damage?",
     f"Mediating every grievance before a protest would save about **R{num('mediation_saving_rm', '{:,.0f}')}m a year** nationally"
     + (f" (likely between R{mediation['saving 95% low']:,.0f}m and R{mediation['saving 95% high']:,.0f}m)."
        if mediation is not None and "saving 95% low" in mediation else "."),
     "Fund mediation and early engagement at universities before funding security.",
     "A fair estimate of the size of the prize; it assumes each action works the way it did in past protests.",
     "views/savings.py", "Savings by action", ["model4_bayesian_network"]),
    ("1b, 1e", "How much money should Sasria keep ready?",
     f"About **R{num('expected_loss_rm', '{:,.0f}')}m** in a normal year, and **R{num('var995_rm', '{:,.0f}')}m** for a bad year that "
     "comes once in 200 years.",
     "Hold protest-risk capital for the 1-in-200 year, as a range, and re-check it every year.",
     "Both unseen years (2024, 2025) landed inside its range, but actual losses ran about 24% above the central prediction, "
     "and the bad year moves by about R1.7bn with the weight given to real episodes: present it as a range (R4.2bn to R5.9bn).",
     "views/capital.py", "Capital at risk", ["model5_actuarial_loss", "model5b_backtest_sensitivity"]),
    ("1d", "What should each university's risk cost, and how can it cost less?",
     f"Early engagement would cut a typical university's price by about **{price_cut:.0%}**." if price_cut is not None
     else "Each university's price, now and with early engagement.",
     "Offer a premium credit to universities that engage every grievance early.",
     "Indicative, not a tariff: it rests on how engaged and non-engaged protests ended in the data.",
     "views/pricing.py", "Pricing for Sasria", ["model5c_university_risk_price", "model5d_engagement_discount"]),
    ("2a–2c", "Do protests spread from campus to campus?",
     f"**No.** They come in national hot periods of about **{num('hot_period_days', '{:.0f}')} days** that hit many campuses at once. "
     "Campuses share a cause rather than setting each other off.",
     "Watch national pressure, not single campuses, and engage everywhere when it rises.",
     "Tested directly: activity before and after a protest is the same, which is what you see without contagion.",
     "views/spread.py", "Does protest spread?", ["model1b_hawkes_timescale", "model1f_event_study", "model1e_spread_structures"]),
    ("2b, 2d", "Can we see protests coming?",
     f"Roughly. A day ahead the forecast picks the right campus-day **{num('early_warning_auc', '{:.0%}')}** of the time, a week ahead "
     f"**{num('week_auc', '{:.0%}')}**, against {num('seasonal_auc', '{:.0%}')} and {num('week_seasonal_auc', '{:.0%}')} from the "
     "calendar alone.",
     "Use the weekly watchlist to time engagement, especially when protests are building.",
     "A little better than the calendar on its own, and much better at the size of a surge.",
     "views/watch.py", "Next wave", ["model1d_hawkes_early_warning", "model1g_week_ahead", "model1g_wave_alert"]),
    ("2e", "Do student complaints warn of protests?",
     f"Repeat complaints do: **{num('signal_precision', '{:.0%}')}** of flagged complaints were followed by a protest within "
     f"{num('signal_window_days', '{:.0f}', '30')} days. The wording of a complaint tells us nothing.",
     "Treat a grievance reported again and again as the warning sign, and act on it.",
     "Clear for repeat reports; reading the text was no better than guessing.",
     "views/watch.py", "Next wave", ["model8_grievance_signals"]),
    ("3a–3b", "Which protests turn destructive, and why?",
     (f"Engaging students before a protest lowers the chance of damage by about **{engagement:.0f} percentage points**. "
      if engagement is not None else "") + "What the protest is about, and its size, matter little.",
     "Engage before protests rather than trying to predict single protests.",
     f"Good for setting priorities (right {num('escalation_auc', '{:.0%}')} of the time), not for labelling one protest.",
     "views/escalation.py", "Why protests turn destructive", ["model2a_escalation_models", "model2b_escalation_drivers"]),
    ("4", "Why do some universities lose more money?",
     f"Mostly because they have **more protests** (that explains {num('frequency_share', '{:.0%}')} of the difference), "
     "not because their protests are worse.",
     "Put prevention where protests are frequent; damage per protest is similar everywhere.",
     "Clear across all 26 universities.",
     "views/universities.py", "Universities", ["model3_university_losses"]),
    ("1c", "Should Sasria invest in quantum computing for this?",
     "**No.** A normal computer gives the exact answer faster.", "No action needed.",
     "Tested on the same loss model with a quantum simulator.", None, None, ["model6_quantum_actuarial"]),
]

research.show(key="panel_research_models")

for models_, question, answer, action, sure, link, label, figure_files in CARDS:
    with st.container(border=True, key=f"panel_model_{models_}"):
        head, go_to = st.columns([4, 1.3], vertical_alignment="center")
        with head:
            panel_heading(":material/help:", question)
        if link:
            page_link(go_to, link, f"Open {label}", ":material/arrow_forward:")
        answer_html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", answer)          # markdown bold inside an HTML block
        st.markdown(f'<div class="answer">{answer_html}</div>', unsafe_allow_html=True)
        a, b = st.columns(2, gap="medium")
        a.markdown(f'<div class="card flag"><div class="meta"><b>What to do</b></div><div class="body">{action}</div></div>',
                   unsafe_allow_html=True)
        b.markdown(f'<div class="card calm"><div class="meta"><b>How sure we are</b></div><div class="body">{sure}</div>'
                   f'<div class="chips"><span class="chip">Model {models_}</span></div></div>', unsafe_allow_html=True)
        shown = [f for f in figures.MODEL_FIGURES if f.file in figure_files and (art.ARTIFACTS / "figures" / f"{f.file}.png").exists()]
        if shown:
            with st.expander("See the chart from the notebook"):
                for figure in shown:
                    figures.show(figure)

with st.expander("For analysts: scores on unseen data, the notebook's own summary, and the model tables"):
    def fmt(key, pattern="{:.3f}"):
        return pattern.format(h[key]) if key in h else "pending"
    board = pd.DataFrame([
        ["1a", "Bayesian network", "mediation " + fmt("mediation_saving_rm", "R{:,.0f}m/yr"), "status quo"],
        ["1b", "Negative binomial × GPD tail + credibility", "1-in-200 " + fmt("var995_rm", "R{:,.0f}m"), "backtest 2024–25 (1e)"],
        ["2a–2b", "Size-aware Hawkes", f"next-day AUC {fmt('early_warning_auc')}", f"seasonal-only {fmt('seasonal_auc')}"],
        ["2c", "Event study + time reversal", "after/before " + fmt("after_before_destructive_same", "{:.2f}"), "contagion would be ≫ 1"],
        ["2d", "Hawkes, 7 days ahead", f"AUC {fmt('week_auc')}", f"seasonal-only {fmt('week_seasonal_auc')}"],
        ["2e", "Grievance signals", f"AUC {fmt('signal_auc')}", f"words only {fmt('signal_words_auc')}"],
        ["3a–3b", "Logistic regression (+ LightGBM, SHAP)", f"AUC {fmt('escalation_auc')}", f"LightGBM {fmt('lightgbm_auc')}"],
        ["4", "Hierarchical Bayesian", "frequency share " + fmt("frequency_share", "{:.0%}"), "—"],
    ], columns=["model", "method", "result on unseen data", "compared with"])
    st.dataframe(board, hide_index=True)
    if art.has("model_summary"):
        st.markdown("**The notebook's own summary (Model 5)**")
        st.dataframe(art.table("model_summary"), hide_index=True)
    tables = {"Escalation scores": "escalation_scores", "Early-warning scores": "early_warning_scores",
              "Week-ahead scores": "week_ahead_scores", "Hot-period clustering": "hawkes_clustering",
              "Action scenarios": "bn_scenarios", "Capital (risk table)": "actuarial_risk", "Backtest": "actuarial_backtest",
              "Credibility sensitivity": "actuarial_sensitivity", "Quantum benchmark": "quantum_race",
              "Grievance signal scores": "grievance_signal_scores", "Real damage episodes": "real_episodes"}
    available = {k: v for k, v in tables.items() if art.has(v)}
    if available:
        pick = st.selectbox("Model table", list(available))
        st.dataframe(art.table(available[pick]).rename(columns={"index": ""}).round(3), hide_index=True)
footer()
