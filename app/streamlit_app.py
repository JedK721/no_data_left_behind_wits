"""DIRISA Student Datathon 2026 · Challenge 2 dashboard (Streamlit).

Run from the repo root:  .venv/bin/streamlit run app/streamlit_app.py
"""
import sys
import pathlib

import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

st.set_page_config(page_title="Protest Risk Watch · DIRISA 2026", page_icon="🌅", layout="wide", initial_sidebar_state="collapsed")

views = pathlib.Path(__file__).resolve().parent / "views"
# Built around the problem in the team's submission: spot high-risk protests before damage, and act on it.
# Direct links first (the early-warning system, then the models and the data, which the team rates as very important),
# then two menus.
# What if? is deliberately the last page.
page = lambda file, title, icon, path=None, **kw: st.Page(views / file, title=title, icon=icon, url_path=path, **kw)
pages = {
    "": [page("watch.py", "Early warning", ":material/notifications_active:", default=True),
         page("models.py", "Models", ":material/insights:", "models"),
         page("story.py", "Data story", ":material/auto_stories:", "data-story"),
         page("data.py", "Data & Power BI", ":material/database:", "data")],
    "Findings": [page("spread.py", "Does protest spread?", ":material/hub:", "spread"),
                 page("escalation.py", "Why protests turn destructive", ":material/local_fire_department:", "escalation"),
                 page("damage.py", "Damage and recovery", ":material/construction:", "damage"),
                 page("universities.py", "Universities", ":material/school:", "university")],
    "Act": [page("playbook.py", "Stakeholder playbook", ":material/handshake:", "playbook"),
            page("costs.py", "What a protest costs", ":material/payments:", "costs"),
            page("whatif.py", "What if?", ":material/tune:", "what-if")],
}
st.navigation(pages, position="top").run()
