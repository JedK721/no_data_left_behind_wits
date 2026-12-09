# Protest Risk Watch: DIRISA Student Datathon 2026, Challenge 2

A Streamlit dashboard built entirely on the team notebook's models. **Every number comes from the notebook's exported outputs**: the dashboard never retrains a model or types in a figure.

## What problem it solves
The team's submission: Sasria, universities and SRCs lack an evidence-based way to spot high-risk protests **before**
damage happens. The dashboard is that early-warning system: a watchlist of campuses for tomorrow and the next 7 days,
ranked by the insured loss at stake, with the reason and an engagement-first action for each, and the evidence behind
every action. Alerts are a reason to talk sooner, never for pre-emptive security (Constitution s.17).

## Pages (menu order; What if? is last on purpose)
| Page | Submission module | What it shows | Models |
|---|---|---|---|
| **Early warning** | the system | Watchlist (tomorrow / next 7 days), clickable map, warning-message feed, replay of the unseen period as proof | 1D, 1G, 2A, 4, 8 |
| **Models** | — | Scoreboard vs simple baselines, every model chart with a one-line takeaway, analyst tables | all |
| **Data story** | — | The notebook's exploration figures (Figures 1–15), real vs simulated marked | — |
| **Data & Power BI** | — | Sources, CSV pack for Power BI, optional embedded report | — |
| Findings → **Does protest spread?** | research question | Tested, not found: hot periods instead | 1B–1F |
| Findings → **Why protests turn destructive** | 1 | Drivers of damage, dialogue, grievance type | 2A, 2B, Fig 11–12 |
| Findings → **Damage and recovery** | 2 and 3 | Asset priority, recovery time, real cases | Fig 13–14, 5 |
| Findings → **Universities** | — | One profile per university (`?uni=WITS`) | 1C, 1D, 2A, 3, 5C, 5D, 8 |
| Act → **Stakeholder playbook** | 4 | Who does what at each stage, each tied to a number | all |
| Act → **What a protest costs** | 5 | Cost calculator and the awareness gap | 4, Fig 14–15 |
| Act → **What if?** | sliders | Re-run the fitted models | 2B, 4, 5 |

The Protest Watch map is adapted from the team's majorities-at-risk dashboard (municipal base, dashed province borders);
the drop shadow is borrowed from a Displayr map. Boundary sources: `data/geo/SOURCES.md`.

## Updating after the notebook changes
1. In the notebook, make sure the last three cells are `notebook/cells/MODEL_8_grievance_signals.py`, `notebook/cells/MODEL_1G_week_ahead.py` and `notebook/cells/EXPORT_dashboard.py` (paste them in once).
2. Runtime → Run all. The EXPORT cell prints which blocks exported and which are pending, and zips `/content/artifacts.zip`.
3. Unzip into this folder as `artifacts/` (replace the old one). Restart the dashboard.

Or run it all locally (same code, local data copy; your notebook file is not modified):
```bash
.venv/bin/python tools/run_notebook.py "notebook/<notebook>.ipynb" --append notebook/cells/MODEL_8_grievance_signals.py notebook/cells/MODEL_1G_week_ahead.py notebook/cells/EXPORT_dashboard.py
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
