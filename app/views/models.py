"""Models: scoreboard (each model vs its simple baseline), plain-language summary, and every notebook figure."""
import pandas as pd
import streamlit as st

from lib import artifacts as art
from lib import figures
from lib.theme import footer, page_header, panel_heading

page_header("The models behind every number", "What each model asked, how well it did on unseen data, and what it means")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})


def fmt(key, pattern="{:.3f}"):
    return pattern.format(h[key]) if key in h else "pending"


# The team's own one-line descriptions (Models 1-7), plus the two added for the dashboard (1G, 8)
MODEL_LINES = [
    ("1", "checks whether protests spread from campus to campus, or just happen at the same time across the country."),
    ("1G", "looks one week ahead: how many protests to expect at each university in the next 7 days (added for the early-warning watchlist)."),
    ("2", "predicts which protests will turn destructive and finds what drives that."),
    ("3", "explains why some universities lose more money to protest damage than others."),
    ("4", "tests \"what if\" actions, like engaging or mediating before a protest, to see how much damage they prevent."),
    ("5", "works out how much money Sasria should keep ready for protest damage, and what each university's risk costs."),
    ("6", "tests whether quantum computing does Model 5's job better than a normal computer."),
    ("7", "pulls all the models together into one summary for Sasria and the universities."),
    ("8", "checks whether a student grievance can warn of a protest before it happens (the early-warning messages)."),
]
with st.container(border=True, key="panel_model_lines"):
    panel_heading(":material/list_alt:", "What each model does", "In one line each. The scoreboard below shows how well each one did.")
    st.markdown("".join(f'<div class="model-line"><span class="chip">Model {n}</span> {text}</div>' for n, text in MODEL_LINES),
                unsafe_allow_html=True)

st.markdown("#### Honest scoreboard: each model against a simple baseline on data it never saw")
board = pd.DataFrame([
    ["1A–1D", "Hawkes point process", "When do protests come?", f"next-day AUC {fmt('early_warning_auc')}", f"seasonal-only {fmt('seasonal_auc')}", "Small but real gain"],
    ["1G", "Hawkes, one week ahead", "How many protests next week?", f"AUC {fmt('week_auc')}", f"seasonal-only {fmt('week_seasonal_auc')}",
     ("Small gain over the season; stated chances match reality" if h.get("week_auc", 0) > h.get("week_seasonal_auc", 1)
      else "No better than the season alone") if "week_auc" in h else "pending"],
    ["1E–1F", "Linkage + stress tests", "Does protest spread?", "after/before " + fmt("after_before_destructive_same", "{:.2f}"), "contagion would be ≫ 1", "No contagion: hot periods"],
    ["2A–2B", "Logistic + LightGBM + SHAP", "Which protests turn destructive?", f"AUC {fmt('escalation_auc')}", f"LightGBM {fmt('lightgbm_auc')} · coin flip 0.500", "Modest: prioritise, don't label"],
    ["3", "Hierarchical Bayesian", "Why do some universities lose more?", "frequency share " + fmt("frequency_share", "{:.0%}"), "—", "They protest more often"],
    ["4", "Bayesian network", "What is each stakeholder action worth?", "mediation " + fmt("mediation_saving_rm", "R{:,.0f}m/yr"), "status quo", "Size of the prize, not a guarantee"],
    ["5", "Actuarial (NB × GPD + credibility)", "How much capital is at risk?", "1-in-200 " + fmt("var995_rm", "R{:,.0f}m"), "backtest 2024–25", "Synthetic tail is thin"],
    ["6", "Quantum amplitude estimation", "Can quantum compute Sasria's tail risk?", "see quantum table", "exact classical answer", "Ready for future hardware, not better today"],
    ["8", "Grievance signals (TF-IDF + details)", "Does a message warn of a protest?", f"AUC {fmt('signal_auc')}", f"words only {fmt('signal_words_auc')}", "Details warn, words don't"],
], columns=["model", "method", "question", "result on unseen data", "compared with", "verdict"])
st.dataframe(board, hide_index=True)

shown = figures.available(figures.MODEL_FIGURES)
if shown:
    st.markdown("### The models' own charts")
    st.markdown("Each chart comes straight from the notebook, with what it means in one sentence. "
                "The exploration charts are on the **Data story** page.")
    group = None
    for figure in shown:
        if figure.group != group:
            group = figure.group
            st.markdown(f"#### {group}")
        figures.show(figure)
extra = figures.unlisted()
if extra:
    with st.expander(f"Other figures from the notebook ({len(extra)})"):
        for path in extra:
            st.image(str(path), caption=path.stem.replace("_", " "), width="stretch")

st.markdown("### For analysts")
status = info.get("blocks", {})
if status:
    with st.expander("Export status (from the notebook's EXPORT cell)"):
        st.dataframe(pd.DataFrame({"block": list(status), "status": list(status.values())}), hide_index=True)
        st.caption(f"Exported {info.get('exported_at', '?')} · versions {info.get('versions', {})}")

if art.has("model_summary"):
    st.markdown("#### Plain-language summary (MODEL 7)")
    st.dataframe(art.table("model_summary"), hide_index=True)

tables = {"Escalation scores (2A)": "escalation_scores", "Early-warning scores (1D)": "early_warning_scores",
          "Hawkes clustering (1C)": "hawkes_clustering", "Bayesian network scenarios (4)": "bn_scenarios",
          "Actuarial risk (5)": "actuarial_risk", "Backtest (5B)": "actuarial_backtest", "Credibility sensitivity (5B)": "actuarial_sensitivity",
          "Quantum benchmark (6)": "quantum_race", "Grievance signal scores (8)": "grievance_signal_scores",
          "Real episodes used for validation": "real_episodes"}
available = {label: name for label, name in tables.items() if art.has(name)}
if available:
    st.markdown("#### Model tables")
    label = st.selectbox("Table", list(available))
    st.dataframe(art.table(available[label]).rename(columns={"index": ""}).round(3), hide_index=True)

footer(info["disclaimer"])
