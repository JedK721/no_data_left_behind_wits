# Protest Risk Watch: DIRISA Student Datathon 2026, Challenge 2

A Streamlit dashboard built entirely on the team notebook's models. **Every number comes from the notebook's exported outputs**: the dashboard never retrains a model or types in a figure.

## Pages (in menu order; What if? is last on purpose)
| Page | What it shows | Models |
|---|---|---|
| **Protest Watch** | Day-by-day replay of the unseen test period (from 5 Nov 2023). Clickable South Africa map (click a province to zoom in, a university to select it; the Province and University dropdowns follow), red dots for protests, early-warning message feed with "came true" / "false alarm" marks and alerts | 1D, 2A, 8 |
| **Models** | Scoreboard (each model vs a simple baseline on unseen data), every model chart from the notebook in its own panel with a one-line takeaway, analyst tables | all |
| **Data story** | The notebook's exploration figures, one per panel, marked real or simulated data | — |
| **Data & Power BI** | Sources (real vs synthetic), CSV pack for Power BI, optional embedded report | — |
| **Does protest spread?** | The contagion test and its answer (not found), linkage tests, national hot periods, who swings with national waves | 1B–1F |
| **Universities** | One profile per university, shareable as `?uni=WITS` | 1C, 1D, 2A, 3, 5C, 5D, 8 |
| **What if?** | Sliders that re-run the fitted models: escalation risk, stakeholder actions, yearly insured loss | 2B, 4, 5 |

The Protest Watch map is adapted from the team's majorities-at-risk dashboard (municipal base, dashed province borders);
the drop shadow is borrowed from a Displayr map. Boundary sources: `data/geo/SOURCES.md`.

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
Checks: `tools/smoke_test.py` (every page runs), `tools/layout_check.py` (nothing overlaps or is cut off, at five screen sizes), `tools/check_whatif.py` (the What-if page reproduces the notebook's own numbers; run it after every new export), `tools/screenshots.py` (full-page screenshots into `build/screens/`).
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
- Map boundaries (drawn only, no council-level data): Municipal Demarcation Board via HDX and geoBoundaries, see `data/geo/SOURCES.md`.
