"""Read the notebook's exported model outputs (artifacts/). The dashboard never reads raw data or retrains.

If a file is missing (model not run / not exported yet), pages call `pending()` instead of failing.
"""
import json
import pathlib

import numpy as np
import pandas as pd
import streamlit as st

ROOT = pathlib.Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"
GEO = ROOT / "data" / "geo" / "za_provinces.geojson"
SUPPORTED_CONTRACT = 1


@st.cache_data(show_spinner=False)
def manifest() -> dict:
    path = ARTIFACTS / "manifest.json"
    if not path.exists():
        return {"blocks": {}, "headline": {}, "disclaimer": "SYNTHETIC EDUCATIONAL SIMULATION (Sasria SDC 2026).", "missing": True}
    return json.loads(path.read_text())


def has(*names: str) -> bool:
    return all(_path(name).exists() for name in names)


def _path(name: str) -> pathlib.Path:
    return ARTIFACTS / (name if "." in name else f"{name}.parquet")


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame:
    frame = pd.read_parquet(_path(name))
    for column in frame.columns:
        if "date" in column.lower() or column in ("protest_start",):
            try:
                frame[column] = pd.to_datetime(frame[column])
            except (ValueError, TypeError):
                pass
    return frame


@st.cache_data(show_spinner=False)
def json_file(name: str) -> dict:
    return json.loads(_path(f"{name}.json").read_text())


@st.cache_data(show_spinner=False)
def array(name: str) -> np.ndarray:
    return np.load(_path(f"{name}.npy"))


@st.cache_resource(show_spinner=False)
def model(name: str):
    import joblib
    return joblib.load(_path(f"{name}.joblib"))


@st.cache_data(show_spinner=False)
def provinces_geojson() -> dict:
    geo = json.loads(GEO.read_text())
    for feature in geo["features"]:                       # source spelling fix
        name = feature["properties"].get("shapeName", "")
        feature["properties"]["province"] = "Northern Cape" if name == "Nothern Cape" else name
    return geo


def pending(what: str, needs: str):
    st.markdown(f'<div class="pending"><b>{what}: waiting for the notebook.</b><br>'
                f'This view appears once <code>{needs}</code> is exported. Run the notebook to the end '
                f'(including the EXPORT cell) and copy <code>artifacts/</code> into the dashboard.</div>',
                unsafe_allow_html=True)


def headline(key: str, default=None):
    return manifest().get("headline", {}).get(key, default)


def contract_warning():
    info = manifest()
    if info.get("missing"):
        st.error("No `artifacts/` folder found. Run the notebook's EXPORT cell and copy its output here.")
    elif info.get("contract_version") != SUPPORTED_CONTRACT:
        st.warning(f"Artifacts use contract v{info.get('contract_version')}, dashboard expects v{SUPPORTED_CONTRACT}. "
                   "Some views may not match; see CONTRACT.md.")
    import sklearn
    exported = info.get("versions", {}).get("sklearn")
    if exported and exported.split(".")[:2] != sklearn.__version__.split(".")[:2]:
        st.warning(f"The notebook exported its models with scikit-learn {exported}, but the dashboard runs {sklearn.__version__}. "
                   f"Set scikit-learn=={exported} in requirements.txt so the What-if model loads exactly as fitted.")
