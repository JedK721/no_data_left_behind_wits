# Protest Risk Watch: DIRISA Student Datathon 2026, Challenge 2

A Streamlit dashboard built entirely on the team notebook's models. **Every number comes from the notebook's exported outputs**: the dashboard never retrains a model or types in a figure.

## Pages
| Page | What it shows | Models |
|---|---|---|
| **Protest Watch** | Day-by-day replay of the unseen test period (from 5 Nov 2023): province risk map, red pins for protests, grievance signal feed with hit / false-alarm marks and alerts | 1D, 2A, 8 |
| **Does protest spread?** | The contagion test and its answer (not found), linkage tests, national hot periods, who swings with national waves | 1B–1F |
| **What if?** | Sliders that re-run the fitted models: escalation risk, stakeholder actions, yearly insured loss | 2B, 4, 5 |
| **Universities** | One profile per university, shareable as `?uni=WITS` | 1C, 1D, 2A, 3, 5C, 5D, 8 |
| **Models** | Scoreboard (each model vs a simple baseline on unseen data), summary, all notebook figures | all |
| **Data & Power BI** | Sources (real vs synthetic), CSV pack for Power BI, optional embedded report | — |

## Updating after the notebook changes
1. In the notebook, make sure the last two cells are `notebook/cells/MODEL_8_grievance_signals.py` and `notebook/cells/EXPORT_dashboard.py` (paste them in once).
2. Runtime → Run all. The EXPORT cell prints which blocks exported and which are pending, and zips `/content/artifacts.zip`.
3. Unzip into this folder as `artifacts/` (replace the old one). Restart the dashboard.

Or run it all locally (same code, local data copy; your notebook file is not modified):
```bash
.venv/bin/python tools/run_notebook.py "notebook/<notebook>.ipynb" --append notebook/cells/MODEL_8_grievance_signals.py notebook/cells/EXPORT_dashboard.py
```
Only the variable names in `CONTRACT.md` need to stay stable.

## Run the dashboard
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/streamlit run app/streamlit_app.py
```
Checks: `tools/smoke_test.py` (every page runs), `tools/check_whatif.py` (the What-if page reproduces the notebook's own numbers; run it after every new export), `tools/screenshots.py` (full-page screenshots into `build/screens/`).
Restart the dashboard after changing its code: it does not reload on its own.

Version history is local only (`git log`): the repository has no remote and is never pushed.

## Colours
Interface: Sasria logo black `#000000`, gold `#FDB820`, red `#EF4036` (red = protests and alerts only), notebook green `#0B3D2E` and sage `#4F9A7A`.
Chart series use the nearest colour-blind-safe steps: green `#1E7A55`, gold `#D4960C` (always direct-labelled), red `#E5392E`.

## Honesty rules built in
- Replay, not live: the data ends March 2026.
- No contagion arrows: MODEL 1F found none.
- Grievance text predicts nothing on its own (MODEL 8: AUC ≈ 0.51); the feed ranks by recorded details (mostly repeat reports) and shows text for context.
- What-if results are associations in synthetic data; slider ranges stay inside the training data.
- Province boundaries: geoBoundaries ZAF ADM1 (Municipal Demarcation Board via OCHA), CC BY 3.0 IGO.
