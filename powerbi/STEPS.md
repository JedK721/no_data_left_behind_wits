# Power BI report for Protest Risk Watch: step by step

You need: a Windows PC, about an hour, and a Microsoft work or school account (for example your Wits address) for the
publishing part. Everything in this pack comes from the notebook's export, so the numbers match the dashboard.

Pack contents: `data/` (10 tables), `sasria_theme.json` (the dashboard's colours), `measures.dax` (ready-made calculations), this file.

---

## Part A: build the report (Power BI Desktop, free)

1. **Install Power BI Desktop** from the Microsoft Store (search "Power BI Desktop"). It is free.
2. **Unzip this pack** somewhere easy, for example `Documents\ProtestRiskWatch`.
3. **Open Power BI Desktop → Blank report.**
4. **Load the tables:** Home → Get data → Text/CSV → pick `data\universities.csv` → Load.
   Repeat for every file in `data\` (10 files). If a date column shows as text, click Transform data, set its type to
   Date, then Close & Apply.
5. **Apply the colours:** View → Themes → Browse for themes → `sasria_theme.json`.
6. **Add a calendar:** Modeling → New table, paste:
   `Calendar = CALENDAR ( DATE ( 2023, 11, 5 ), DATE ( 2026, 3, 31 ) )`
   Then Table tools → Mark as date table → choose `Date`.
7. **Connect the tables** (Model view, the third icon on the left): drag
   - `universities[university_id]` onto `university_id` in `daily_forecast`, `weekly_forecast`, `protests`, `warnings`,
     `risk_price` and `university_impact` (one-to-many each time);
   - `Calendar[Date]` onto `date` in `daily_forecast`, `weekly_forecast`, `protests` and `warnings`.
8. **Add the calculations:** Home → New measure, paste one measure from `measures.dax`, press Enter. Repeat for each.
9. **Build the pages** (these mirror the dashboard):
   - **Early warning:** a Slicer on `Calendar[Date]` (single value). A Table with `universities[name]`,
     *Chance of a protest next 7 days*, *Protest pressure*, *Warnings*, *Insured loss at stake next 7 days (R)*, sorted
     by the last. Two Cards: *Expected protests tomorrow* and *Protest pressure*.
     Optional map: Azure Map with `universities[lat_approx]` / `[lon_approx]`, bubble size *Expected protests tomorrow*
     (skip it if your organisation has Azure Maps switched off; the dashboard already has the map).
   - **Forecast vs what happened:** a Line and clustered column chart. X axis `Calendar[Date]`; columns *Protests that day*;
     lines *Expected protests tomorrow* and *Normal for the season*.
   - **Money at risk:** a Clustered bar chart of `risk_price[university_id]` with *Risk price (R m)* and
     *Saving if engaging (R m)*; a Table of `scenarios`.
   - **Why protests turn destructive:** a Bar chart of `drivers[name]` by `drivers[change in destructive risk (percentage points)]`.
   - Add a text box on every page: "SYNTHETIC EDUCATIONAL SIMULATION (Sasria SDC 2026)".
10. **Save** as `ProtestRiskWatch.pbix`.

## Part B: publish it and get the link

11. **Sign in** (top right of Power BI Desktop) with your work or school account. Then Home → Publish → My workspace.
12. Go to **app.powerbi.com** → My workspace → open the report.
13. **File → Embed report → Publish to web (public)** → Create embed code → Publish.
    Copy the **link** (it looks like `https://app.powerbi.com/view?r=…`), not the HTML iframe.
14. **Send the link to Claude** (or put it in `.streamlit/secrets.toml` yourself as
    `POWERBI_EMBED_URL = "https://app.powerbi.com/view?r=…"` and restart the dashboard). The report then appears on the
    Data & Power BI page.

**Be aware:** Publish to web makes the report visible to anyone who has the link, with no sign-in. That is acceptable
here only because the data is synthetic. To take it down later: app.powerbi.com → Settings (gear) → Manage embed codes → Delete.

## If "Publish to web" is missing or greyed out

Your organisation's Power BI administrator has switched it off. This is common at universities. Options, best first:
1. **Ask for it to be enabled for you:** the admin setting is Admin portal → Tenant settings → Export and sharing settings →
   *Publish to web*. It can be enabled for a single security group. Wits IT or the DIRISA organisers are the people to ask.
2. **Publish from a teammate's account** whose organisation allows it.
3. **Licence:** if Power BI asks for a Pro licence when you publish, start the free 60-day Power BI Pro trial from the prompt.
4. **Fallback if none of these work in time:** File → Export → Export to PDF in Power BI Desktop, and hand in the `.pbix`
   file with the dashboard. The dashboard's own pages already show every chart in this report.
