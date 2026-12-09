"""DIRISA Student Datathon 2026 · Challenge 2 dashboard (Streamlit).

Run from the repo root:  .venv/bin/streamlit run app/streamlit_app.py
"""
import sys
import pathlib

import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

st.set_page_config(page_title="Protest Risk Watch · DIRISA 2026", page_icon="🌅", layout="wide", initial_sidebar_state="collapsed")

views = pathlib.Path(__file__).resolve().parent / "views"
# Next wave (map, wave alert, who to engage) first, then four headline tabs (the notebook's key results for Sasria), Data & Power BI on its own, then two menus:
# Findings (everything else the notebook shows) and Act (what to do about it, What if? last).
page = lambda file, title, icon, path=None, **kw: st.Page(views / file, title=title, icon=icon, url_path=path, **kw)
pages = {
    "": [page("watch.py", "Next wave", ":material/tsunami:", default=True),
         page("fmf.py", "#FeesMustFall wave", ":material/timeline:", "feesmustfall"),
         page("savings.py", "Savings by action", ":material/savings:", "savings"),
         page("capital.py", "Capital at risk", ":material/account_balance:", "capital"),
         page("pricing.py", "Pricing for Sasria", ":material/sell:", "pricing"),
         page("data.py", "Data & Power BI", ":material/database:", "data")],
    "Findings": [page("spread.py", "Does protest spread?", ":material/hub:", "spread"),
                 page("escalation.py", "Why protests turn destructive", ":material/local_fire_department:", "escalation"),
                 page("damage.py", "Damage and recovery", ":material/construction:", "damage"),
                 page("universities.py", "Universities", ":material/school:", "university"),
                 page("models.py", "Models", ":material/insights:", "models"),
                 page("story.py", "Data story", ":material/auto_stories:", "data-story")],
    "Act": [page("playbook.py", "Stakeholder playbook", ":material/handshake:", "playbook"),
            page("costs.py", "What a protest costs", ":material/payments:", "costs"),
            page("whatif.py", "What if?", ":material/tune:", "what-if")],
}
st.navigation(pages, position="top").run()
