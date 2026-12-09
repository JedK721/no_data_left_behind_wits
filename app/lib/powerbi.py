"""Power BI starter pack: clean tables, a theme in the dashboard's colours, ready-made DAX measures and step-by-step
instructions. Built from artifacts/ (the notebook's export), so it always matches the dashboard.

Used by the Data & Power BI page (download) and by tools/make_powerbi_pack.py (writes powerbi/ on disk).
"""
import io
import json
import zipfile

import numpy as np
import pandas as pd

from . import artifacts as art

GUIDE = art.ROOT / "powerbi" / "STEPS.md"

THEME = {
    "name": "Protest Risk Watch (Sasria + notebook colours)",
    "dataColors": ["#1E7A55", "#D4960C", "#E5392E", "#8C8C86", "#0B3D2E", "#FDB820", "#4F9A7A", "#9A6A05"],
    "background": "#FFFFFF", "foreground": "#000000", "tableAccent": "#0B3D2E",
    "good": "#1E7A55", "neutral": "#D4960C", "bad": "#E5392E",
    "maximum": "#5E4003", "center": "#F3C860", "minimum": "#FFF6DC",
    "textClasses": {"title": {"fontFace": "Segoe UI Semibold", "fontSize": 14, "color": "#000000"},
                    "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#000000"},
                    "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 28, "color": "#000000"}},
    "visualStyles": {"page": {"*": {"background": [{"color": {"solid": {"color": "#F8F3E4"}}, "transparency": 0}]}}},
}

MEASURES = """// Paste each measure into Power BI: Home > New measure (one at a time). Table names match the CSV files.
// Use a single-date slicer on the Calendar table for the watchlist measures: they describe one day's forecast.

Expected protests tomorrow = SUM ( daily_forecast[expected_tomorrow] )
Normal for the season = SUM ( daily_forecast[normal_tomorrow] )
Protest pressure = DIVIDE ( [Expected protests tomorrow], [Normal for the season] )
Protests that day = SUM ( daily_forecast[observed] )
Destructive protests that day = SUM ( daily_forecast[observed_destructive] )

Expected protests next 7 days = SUM ( weekly_forecast[expected_week] )
Chance of a protest next 7 days = 1 - EXP ( - [Expected protests next 7 days] )
Cost per destructive protest (R) = LOOKUPVALUE ( key_numbers[value], key_numbers[name], "cost_per_destructive_protest_r" )
Insured loss at stake next 7 days (R) =
    SUMX ( weekly_forecast, weekly_forecast[expected_week] * RELATED ( universities[destructive_share] ) )
        * [Cost per destructive protest (R)]

Warnings = CALCULATE ( COUNTROWS ( warnings ), warnings[flagged] = TRUE () )
Warnings that came true = DIVIDE (
    CALCULATE ( COUNTROWS ( warnings ), warnings[flagged] = TRUE (), warnings[protest_within_window] = 1 ),
    [Warnings] )

Risk price (R m) = SUM ( risk_price[risk price (R m)] )
Saving if engaging (R m) = SUM ( risk_price[saving (R m)] )
"""


def _clean(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.reset_index(drop=True) if "index" not in frame.columns else frame.rename(columns={"index": "name"})


def tables() -> dict[str, pd.DataFrame]:
    """The report's tables, one row per thing, joined on university_id and date."""
    out = {}
    if art.has("universities"):
        unis = art.table("universities")
        if art.has("university_destructive_share"):
            unis = unis.merge(art.table("university_destructive_share"), on="university_id", how="left")
        out["universities"] = unis
    if art.has("hawkes_daily"):
        out["daily_forecast"] = art.table("hawkes_daily").rename(columns={"expected_hawkes": "expected_tomorrow",
                                                                          "expected_seasonal": "normal_tomorrow"})
    if art.has("hawkes_week"):
        out["weekly_forecast"] = art.table("hawkes_week")
    if art.has("protests_test"):
        out["protests"] = art.table("protests_test").rename(columns={"event_start_date": "date"})
    if art.has("grievance_signals"):
        keep = ["grievance_id", "date_reported", "university_id", "campus_name", "category", "reporting_channel", "risk", "flagged",
                "protest_within_window", "days_to_protest"]
        out["warnings"] = art.table("grievance_signals")[keep].rename(columns={"date_reported": "date"})
    if art.has("risk_price"):
        price = art.table("risk_price")
        if art.has("risk_price_engagement"):
            price = price.merge(art.table("risk_price_engagement")[["university_id", "price if engaging (R m)", "saving (R m)"]],
                                on="university_id", how="left")
        out["risk_price"] = price
    for source, name in [("university_impact", "university_impact"), ("bn_scenarios", "scenarios"), ("escalation_drivers", "drivers")]:
        if art.has(source):
            out[name] = _clean(art.table(source))
    headline = art.manifest().get("headline", {})
    out["key_numbers"] = pd.DataFrame([{"name": k, "value": float(v)} for k, v in headline.items()
                                       if isinstance(v, (int, float, np.floating)) and not isinstance(v, bool)])
    return out


def pack() -> bytes:
    """Zip: data/*.csv, sasria_theme.json, measures.dax, STEPS.md."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, frame in tables().items():
            archive.writestr(f"data/{name}.csv", frame.to_csv(index=False))
        archive.writestr("sasria_theme.json", json.dumps(THEME, indent=2))
        archive.writestr("measures.dax", MEASURES)
        if GUIDE.exists():
            archive.writestr("STEPS.md", GUIDE.read_text())
    return buffer.getvalue()
