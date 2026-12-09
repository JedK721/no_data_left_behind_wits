"""DIRISA Student Datathon 2026 · Challenge 2 dashboard (Streamlit).

Run from the repo root:  .venv/bin/streamlit run app/streamlit_app.py
"""
import sys
import pathlib

import streamlit as st

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

st.set_page_config(page_title="Protest Risk Watch · DIRISA 2026", page_icon="🌅", layout="wide", initial_sidebar_state="collapsed")

views = pathlib.Path(__file__).resolve().parent / "views"
pages = [                                   # What if? is last on purpose; Models, Data story and Data come straight after the map
    st.Page(views / "watch.py", title="Protest Watch", icon=":material/map:", default=True),
    st.Page(views / "models.py", title="Models", icon=":material/insights:", url_path="models"),
    st.Page(views / "story.py", title="Data story", icon=":material/auto_stories:", url_path="data-story"),
    st.Page(views / "data.py", title="Data & Power BI", icon=":material/database:", url_path="data"),
    st.Page(views / "spread.py", title="Does protest spread?", icon=":material/hub:", url_path="spread"),
    st.Page(views / "universities.py", title="Universities", icon=":material/school:", url_path="university"),
    st.Page(views / "whatif.py", title="What if?", icon=":material/tune:", url_path="what-if"),
]
st.navigation(pages, position="top").run()
