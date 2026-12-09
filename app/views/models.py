"""Models: scoreboard (each model vs its simple baseline), plain-language summary, and every notebook figure."""
import pandas as pd
import streamlit as st

from lib import artifacts as art
from lib import figures
from lib.theme import footer, page_header

page_header("The models behind every number", "What each model asked, how well it did on unseen data, and what it means")
art.contract_warning()
info = art.manifest()
h = info.get("headline", {})


def fmt(key, pattern="{:.3f}"):
    return pattern.format(h[key]) if key in h else "pending"


st.markdown("#### Honest scoreboard: each model against a simple baseline on data it never saw")
board = pd.DataFrame([
    ["1A–1D", "Hawkes point process", "When do protests come?", f"next-day AUC {fmt('early_warning_auc')}", f"seasonal-only {fmt('seasonal_auc')}", "Small but real gain"],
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
