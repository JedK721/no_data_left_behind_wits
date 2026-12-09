"""Data sources, honesty notes, and the Power BI hand-off (CSV pack + optional embedded report)."""
import io
import os
import zipfile

import streamlit as st
import streamlit.components.v1 as components

from lib import artifacts as art
from lib import powerbi
from lib.theme import footer, page_header

page_header("Data & Power BI", "The data behind the dashboard, and the Power BI report")
art.contract_warning()
info = art.manifest()

st.markdown("""
#### Sources
| Source | Real or synthetic | Used for |
|---|---|---|
| Sasria SDC 2026 package: protest incidents, claims, grievances, operations, awareness survey | **Synthetic** (educational simulation) | All models |
| Universities table (location, type, HDI status) | Real | Map points, linkage tests (Model 2a) |
| SCAD South Africa events, 1990–2017 | Real | Historical context |
| Protest episodes 2015–2016 and later, dated national events | Real | Reality check, credibility weighting of the loss tail (Model 1b) |
| Province and municipal boundaries (Municipal Demarcation Board via HDX and geoBoundaries, CC BY IGO) | Real (map shapes only) | Map |

#### What the dashboard will not do
- Show data as live: the data ends in March 2026, so the Early-warning watchlist (under Act) is a **replay** of the period no model was trained on.
- Draw protest "spreading" between campuses: our contagion test (Model 2c) found none.
- Show a number it did not read from the notebook's exported outputs.
""")

st.markdown("#### Power BI")
left, right = st.columns([1, 1.3], gap="large")
with left:
    st.download_button("Download the Power BI starter pack", powerbi.pack(), "protest_risk_watch_powerbi.zip", "application/zip",
                       type="primary", icon=":material/download:")
    st.caption("10 clean tables (joined on university_id and date), a theme in the dashboard's colours, ready-made "
               "calculations (DAX) and step-by-step instructions. Built from the same export as this dashboard.")
    names = sorted(p.stem for p in art.ARTIFACTS.glob("*.parquet")) if art.ARTIFACTS.exists() else []
    if names:
        @st.cache_data(show_spinner=False)
        def csv_pack(files: tuple) -> bytes:
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                for name in files:
                    archive.writestr(f"{name}.csv", art.table(name).to_csv(index=False))
            return buffer.getvalue()
        st.download_button("Every model output as CSV (for analysts)", csv_pack(tuple(names)), "dirisa_model_outputs.zip",
                           "application/zip", icon=":material/table:")
with right:
    with st.expander("How to build and publish the Power BI report, step by step", expanded=False):
        st.markdown(powerbi.GUIDE.read_text() if powerbi.GUIDE.exists() else "Guide missing: powerbi/STEPS.md")

st.markdown("#### Embedded Power BI report")
try:
    embed_url = st.secrets.get("POWERBI_EMBED_URL", "") or os.environ.get("POWERBI_EMBED_URL", "")
except Exception:
    embed_url = os.environ.get("POWERBI_EMBED_URL", "")
if embed_url:
    components.iframe(embed_url, height=680)
    st.caption("Published from Power BI with Publish to web. The data is synthetic (Sasria SDC 2026).")
else:
    st.markdown('<div class="pending"><b>Waiting for the published report.</b><br>Build it with the starter pack, publish it with '
                '<i>Publish to web</i> (steps above, Part B), and put the link in <code>.streamlit/secrets.toml</code> as '
                '<code>POWERBI_EMBED_URL = "https://app.powerbi.com/view?r=…"</code>. The report then appears here.</div>',
                unsafe_allow_html=True)
footer(info["disclaimer"])
