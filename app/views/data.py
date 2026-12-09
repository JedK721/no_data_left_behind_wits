"""Data sources, honesty notes, and the Power BI hand-off (CSV pack + optional embedded report)."""
import io
import os
import zipfile

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from lib import artifacts as art
from lib.theme import footer, page_header

page_header("Data & Power BI", "Where every number comes from, and how Power BI users get the same data")
art.contract_warning()
info = art.manifest()

st.markdown("""
#### Sources
| Source | Real or synthetic | Used for |
|---|---|---|
| Sasria SDC 2026 package: protest incidents, claims, grievances, operations, awareness survey | **Synthetic** (educational simulation) | All models |
| Universities table (location, type, HDI status) | Real | Map points, linkage tests (MODEL 1E) |
| SCAD South Africa events, 1990–2017 | Real | Historical context |
| Protest episodes 2015–2016 and later, dated national events | Real | Reality check, credibility weighting of the loss tail (MODEL 5) |
| Province boundaries (geoBoundaries ZAF ADM1, from the Municipal Demarcation Board, CC BY 3.0 IGO) | Real (map shapes only) | Map background |

#### What the dashboard will not do
- Show data as live: the data ends in March 2026, so the Protest Watch is a **replay** of the period no model was trained on.
- Draw protest "spreading" between campuses: our contagion test (MODEL 1F) found none.
- Show a number it did not read from the notebook's exported outputs.
""")

st.markdown("#### For Power BI users")
names = sorted(p.stem for p in art.ARTIFACTS.glob("*.parquet")) if art.ARTIFACTS.exists() else []
if names:
    @st.cache_data(show_spinner=False)
    def csv_pack(files: tuple) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                archive.writestr(f"{name}.csv", art.table(name).to_csv(index=False))
            archive.writestr("README.txt", "Model outputs exported from the DIRISA Challenge 2 notebook. SYNTHETIC data (Sasria SDC 2026).\n"
                                           "Join keys: university_id (universities.csv), event_id, grievance_id, date.\n")
        return buffer.getvalue()
    left, right = st.columns([1, 1.4])
    with left:
        st.download_button("⬇ Download all model outputs as CSV (zip)", csv_pack(tuple(names)), "dirisa_model_outputs.zip",
                           "application/zip", type="primary")
        st.caption("In Power BI Desktop: Get data → Folder → point at the unzipped folder. "
                   "Relate tables on university_id; date tables on date / event_start_date / date_reported.")
    with right:
        st.dataframe(pd.DataFrame({"table": names}), hide_index=True, height=240)

st.markdown("#### Embedded Power BI report (optional)")
try:
    embed_url = st.secrets.get("POWERBI_EMBED_URL", "") or os.environ.get("POWERBI_EMBED_URL", "")
except Exception:
    embed_url = os.environ.get("POWERBI_EMBED_URL", "")
if embed_url:
    components.iframe(embed_url, height=640)
else:
    st.markdown("Not set up. To show a Power BI report here, publish it with **Publish to web** (needs your tenant admin to allow it; "
                "the report becomes public, acceptable here only because the data is synthetic) and put the link in "
                "`.streamlit/secrets.toml` as `POWERBI_EMBED_URL = \"…\"`.")
footer(info["disclaimer"])
