# Protest Risk Watch: DIRISA Student Datathon 2026, Challenge 2

A Streamlit dashboard built entirely on the team notebook's models. **Every number comes from the notebook's exported outputs**: the dashboard never retrains a model or types in a figure.

## What problem it solves
**Research question** (submission and notebook cell 1): *Do campus protests spread via measurable provincial and temporal
contagion, where unrest at one university significantly raises protest onset or escalation risk at nearby institutions within
short time windows?* Answered at the top of Next wave, #FeesMustFall wave, Does protest spread? and Models: **no** on both
counts (Model 2c event study and time reversal; Model 2c provincial test), with national hot periods instead (Model 2a).

The team's submission: Sasria, universities and SRCs lack an evidence-based way to spot high-risk protests **before**
damage happens. The dashboard is that early-warning system: a watchlist of campuses for tomorrow and the next 7 days,
ranked by the insured loss at stake, with the reason and an engagement-first action for each, and the evidence behind
every action. Alerts are a reason to talk sooner, never for pre-emptive security (Constitution s.17).

## Pages (menu order; What if? is last on purpose)
| Page | What it shows | Notebook |
|---|---|---|
| **Next wave** (opening tab) | Next-wave alert (national 7-day forecast vs alert level, tested on the unseen period), clickable map (tomorrow / next 7 days), who to engage first, warning messages, replay | Models 2b, 2d, 2e |
| **#FeesMustFall wave** | Real protests Oct 2015 – Nov 2016, one lane per university, national triggers, hot periods shaded | Figure 4, Model 2a |
| **Savings by action** | Rand saved per year by each action before a protest, with 95% ranges | Model 1a |
| **Capital at risk** | 20,000 simulated years of insured loss, with the normal year, 1-in-20 and 1-in-200 marked | Model 1b, 1e |
| **Pricing for Sasria** | Each university's price today vs with early engagement; the premium-credit action | Model 1d |
| **Data & Power BI** | Sources, Power BI starter pack and guide, embedded report | — |
| Findings → Does protest spread?, Why protests turn destructive, Damage and recovery, Universities, Models (what the models tell Sasria), Data story | | 2a–2c, 3a–3b, 4, Figures 1–12 |
| Act → Stakeholder playbook, What a protest costs, What if? | | 2b, 2d, 2e, 1a, 1b |

Model numbers follow the notebook from v9 (Copy_of_Challenge2_final (3)): 1a–1e Sasria money, 2a–2c timing and contagion,
3a–3b escalation, 4 university losses, 5 summary. Added for the dashboard: 2d (one week ahead), 2e (grievance warnings).

The watchlist map is adapted from the team's majorities-at-risk dashboard (municipal base, dashed province borders);
the drop shadow is borrowed from a Displayr map. Boundary sources: `data/geo/SOURCES.md`.

## Updating after the notebook changes
1. In the notebook, make sure the last four cells are `notebook/cells/MODEL_2c_provincial.py` (the provincial half of the research question), `notebook/cells/MODEL_8_grievance_signals.py`, `notebook/cells/MODEL_1G_week_ahead.py` and `notebook/cells/EXPORT_dashboard.py` (paste them in once). The dashboard never edits the notebook itself.
2. Runtime → Run all. The EXPORT cell prints which blocks exported and which are pending, and zips `/content/artifacts.zip`.
3. Unzip into this folder as `artifacts/` (replace the old one). Restart the dashboard.

Or run it all locally (same code, local data copy; your notebook file is not modified):
```bash
.venv/bin/python tools/run_notebook.py "notebook/<notebook>.ipynb" --append notebook/cells/MODEL_2c_provincial.py notebook/cells/MODEL_8_grievance_signals.py notebook/cells/MODEL_1G_week_ahead.py notebook/cells/EXPORT_dashboard.py
```
Only the variable names in `CONTRACT.md` need to stay stable.

## Run the dashboard
```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/streamlit run app/streamlit_app.py
```
Checks: `tools/smoke_test.py` (every page runs), `tools/layout_check.py` (nothing overlaps or is cut off, at five screen sizes), `tools/check_whatif.py` (the What-if page reproduces the notebook's own numbers; run it after every new export), `tools/screenshots.py` (full-page screenshots into `build/screens/`).
Restart the dashboard after changing its code: it does not reload on its own.

## Deploy (Streamlit Community Cloud)
The code lives in a private GitHub repository. On share.streamlit.io: repository `JedK721/no_data_left_behind_wits`, branch `main`,
main file `app/streamlit_app.py`, Python 3.12 (Advanced settings). Put the Power BI link under Advanced settings → Secrets as
`POWERBI_EMBED_URL = "…"`; never commit `.streamlit/secrets.toml`. The raw CSVs (`data/raw/`) and the notebooks stay out of the
repository; `artifacts/` is committed because the app reads it, and it contains row-level tables derived from Sasria's data, so
check the datathon's data rules before making the repository or the app public.

## Colours
Interface: Sasria logo black `#000000`, gold `#FDB820`, red `#EF4036` (red = protests and alerts only), notebook green `#0B3D2E` and sage `#4F9A7A`.
Chart series use the nearest colour-blind-safe steps: green `#1E7A55`, gold `#D4960C` (always direct-labelled), red `#E5392E`.

## Honesty rules built in
- Replay, not live: the data ends March 2026.
- No contagion arrows: MODEL 1F found none.
- Grievance text predicts nothing on its own (MODEL 8: AUC ≈ 0.51); the feed ranks by recorded details (mostly repeat reports) and shows text for context.
- What-if results are associations in synthetic data; slider ranges stay inside the training data.
- Map boundaries (drawn only, no council-level data): Municipal Demarcation Board via HDX and geoBoundaries, see `data/geo/SOURCES.md`.
# no_data_left_behind_wits
