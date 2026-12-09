"""Data story: the notebook's exploration figures, one per panel, in reading order (data -> protest in SA -> who pays)."""
import streamlit as st

from lib import artifacts as art
from lib import figures
from lib.theme import footer, page_header

page_header("The data story", "What the data shows before any model: the notebook's exploration figures, one at a time")
art.contract_warning()
info = art.manifest()

st.markdown("The notebook explores the data before it models anything. Each figure below is shown full size with what it "
            "means in one sentence. **Real data** means public records of real protests and claims. **Simulated data** "
            "is Sasria's invented competition package, so it describes no real university.")

shown = figures.available(figures.STORY_FIGURES)
if not shown:
    art.pending("Exploration figures", "figures/fig*.png")
group = None
for figure in shown:
    if figure.group != group:
        group = figure.group
        st.markdown(f"### {group}")
    figures.show(figure)
footer(info["disclaimer"])
