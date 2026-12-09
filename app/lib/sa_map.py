"""South Africa map for Protest Watch, adapted from the team's majorities-at-risk dashboard (Plotly geo).

- 213 municipalities as the base (thin white lines), coloured by their province's value
- dashed dark province borders, province names with a white outline, a soft drop shadow under the country
  (the shadow idea comes from the Displayr "Rat sightings in New York City" map)
- universities, warning rings and protest dots on top; every layer is clickable
- the map is fixed: no dragging or zooming out; it frames the whole country or the chosen province

`figure()` returns the Plotly figure and `click()` turns a click on it into a province or a university.
"""
import json
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import artifacts as art
from .theme import HEAT_RAMP, INK, NB_GREEN, SASRIA_GOLD, SASRIA_RED

GEO = art.ROOT / "data" / "geo"
PREFIX_TO_PROVINCE = {"EC": "Eastern Cape", "FS": "Free State", "GT": "Gauteng", "KZN": "KwaZulu-Natal", "LIM": "Limpopo",
                      "MP": "Mpumalanga", "NW": "North West", "NC": "Northern Cape", "WC": "Western Cape",
                      "BUF": "Eastern Cape", "NMA": "Eastern Cape", "CPT": "Western Cape", "EKU": "Gauteng", "JHB": "Gauteng",
                      "TSH": "Gauteng", "ETH": "KwaZulu-Natal", "MAN": "Free State"}
# Province names as close to each province's centre as they can be while clear of every university, warning ring and
# other name (worked out by tools/place_labels.py).
# (lon, lat, font size). Gauteng is too small: its name sits outside with a pointer line.
LABELS = {"Northern Cape": (21.40, -29.49, 13), "Eastern Cape": (26.44, -32.10, 13), "Western Cape": (20.62, -33.03, 13),
          "Free State": (26.86, -28.38, 13), "North West": (25.52, -25.95, 13), "Limpopo": (28.97, -23.13, 13),
          "KwaZulu-Natal": (30.88, -28.15, 11), "Mpumalanga": (30.06, -26.19, 11)}
GAUTENG_LABEL = (26.15, -24.35)
GAUTENG_POINTER = ([26.25, 27.55], [-24.45, -25.6])
NEIGHBOURS = {"Lesotho": (28.25, -29.55), "Eswatini": (31.5, -26.85)}
NEIGHBOUR_BORDER = "#77776F"            # borders of the provinces around the chosen one
NEIGHBOUR_LAND = "#EEEAE0"              # Lesotho
SHADOW = "rgba(11, 61, 46, 0.30)"       # notebook green, see-through
HALO = "1px 1px 2px white, -1px -1px 2px white, 1px -1px 2px white, -1px 1px 2px white, 0 0 3px white"


@st.cache_data(show_spinner=False)
def _geo() -> dict:
    municipalities = json.loads((GEO / "za_municipalities.geojson").read_text())
    codes, provinces, names = [], [], []
    for feature in municipalities["features"]:
        code = feature["properties"]["code"]
        feature["id"] = code
        codes.append(code)
        names.append(feature["properties"]["name"])
        provinces.append(PREFIX_TO_PROVINCE[re.match(r"[A-Z]+", code).group(0)])
    borders, boxes = {}, {}
    for feature in json.loads((GEO / "za_provinces_simplified.geojson").read_text())["features"]:
        geometry = feature["geometry"]
        polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        lon, lat = [], []
        for polygon in polygons:
            for ring in polygon:
                lon += [p[0] for p in ring] + [None]
                lat += [p[1] for p in ring] + [None]
        name = feature["properties"]["name"]
        borders[name] = (lon, lat)
        xs, ys = [v for v in lon if v is not None], [v for v in lat if v is not None]
        boxes[name] = (min(xs), max(xs), min(ys), max(ys))
    table = pd.DataFrame({"code": codes, "municipality": names, "province": provinces})
    return {"geojson": municipalities, "table": table, "borders": borders, "boxes": boxes}


@st.cache_data(show_spinner=False)
def _lesotho() -> dict:
    """Lesotho's outline: the gap inside the provinces (built once by tools/make_lesotho_gap.py)."""
    return json.loads((GEO / "lesotho_gap.geojson").read_text())


@st.cache_data(show_spinner=False)
def _shadow(shift: float) -> dict:
    """The province shapes moved `shift` degrees right and 1.3 × shift down."""
    provinces = json.loads((GEO / "za_provinces_simplified.geojson").read_text())

    def move(ring):                      # reversed: this file winds its rings the other way from what Plotly fills
        return [[x + shift, y - 1.3 * shift] for x, y in reversed(ring)]
    for feature in provinces["features"]:
        geometry = feature["geometry"]
        if geometry["type"] == "Polygon":
            geometry["coordinates"] = [move(r) for r in geometry["coordinates"]]
        else:
            geometry["coordinates"] = [[move(r) for r in polygon] for polygon in geometry["coordinates"]]
    return provinces


def _lighten(hex_colour: str, amount: float = 0.5) -> str:
    """Mix a colour with white: neighbours keep their shade, just softer."""
    rgb = [int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02X}" for c in rgb)


def _inside(lon: np.ndarray, lat: np.ndarray, ring: np.ndarray) -> np.ndarray:
    """Ray casting for many points at once (as in the majorities dashboard)."""
    x1, y1 = ring[:, 0], ring[:, 1]
    x2, y2 = np.roll(x1, -1), np.roll(y1, -1)
    crosses = ((y1[None, :] > lat[:, None]) != (y2[None, :] > lat[:, None])) & (
        lon[:, None] < x1[None, :] + (lat[:, None] - y1[None, :]) * (x2 - x1)[None, :] / np.where(y2 == y1, 1e-12, y2 - y1)[None, :])
    return crosses.sum(axis=1) % 2 == 1


@st.cache_data(show_spinner=False)
def _neighbour_labels(focus: str, dots: tuple) -> dict:
    """Where to write each neighbouring province's name inside the zoomed frame: inside the province, away from
    the frame edge, its border and the universities. Provinces with too little showing get no name."""
    lon_range, lat_range, width = _frame(focus)
    grid_lon, grid_lat = np.meshgrid(np.linspace(*lon_range, 40), np.linspace(*lat_range, 40))
    grid_lon, grid_lat = grid_lon.ravel(), grid_lat.ravel()
    dots = np.array(dots) if dots else np.empty((0, 2))
    edge = np.minimum.reduce([grid_lon - lon_range[0], lon_range[1] - grid_lon, grid_lat - lat_range[0], lat_range[1] - grid_lat])
    labels = {}
    for name, (lon, lat) in _geo()["borders"].items():
        if name == focus:
            continue
        rings, ring = [], []
        for x, y in zip(lon, lat):
            if x is None:
                rings.append(np.array(ring)); ring = []
            else:
                ring.append((x, y))
        main = max(rings, key=len)
        inside = _inside(grid_lon, grid_lat, main)
        if inside.sum() < 6:
            continue
        cand_lon, cand_lat = grid_lon[inside], grid_lat[inside]
        to_border = np.min(np.hypot(cand_lon[:, None] - main[None, :, 0], cand_lat[:, None] - main[None, :, 1]), axis=1)
        to_dot = (np.min(np.hypot(cand_lon[:, None] - dots[None, :, 0], cand_lat[:, None] - dots[None, :, 1]), axis=1)
                  if len(dots) else np.full(len(cand_lon), np.inf))
        clearance = np.minimum.reduce([to_border, to_dot, edge[inside] * 0.8])
        best = int(np.argmax(clearance))
        if clearance[best] > 0.05 * width:
            labels[name] = (float(cand_lon[best]), float(cand_lat[best]))
    return labels


def _frame(province: str | None) -> tuple[list, list, float]:
    """Longitude and latitude ranges that frame the country or one province, and its width in degrees."""
    boxes = _geo()["boxes"]
    chosen = [boxes[province]] if province else list(boxes.values())
    x0, x1 = min(b[0] for b in chosen), max(b[1] for b in chosen)
    y0, y1 = min(b[2] for b in chosen), max(b[3] for b in chosen)
    pad = max(0.3, 0.06 * max(x1 - x0, y1 - y0))
    return [x0 - pad, x1 + pad], [y0 - pad, y1 + pad], x1 - x0


def figure(province_values: pd.DataFrame, edges: np.ndarray, focus: str | None, universities: pd.DataFrame,
           rings: pd.DataFrame, pins: pd.DataFrame, chosen_university: str | None) -> go.Figure:
    """province_values: index province, columns value, line1, line2. universities: university_id, name, lat, lon, line1, line2."""
    geo = _geo()
    fig = go.Figure()
    lon_range, lat_range, width = _frame(focus)

    # drop shadow: the provinces shifted down and right, drawn first (as a choropleth, so it stays underneath)
    fig.add_trace(go.Choropleth(geojson=_shadow(round(0.012 * width, 3)), locations=list(geo["borders"]), z=[1] * len(geo["borders"]),
                                featureidkey="properties.name", colorscale=[[0, SHADOW], [1, SHADOW]], showscale=False,
                                marker=dict(line=dict(width=0)), hoverinfo="skip", meta="shadow"))

    # Lesotho: land, not sea, so it covers the shadow that falls into the gap
    fig.add_trace(go.Choropleth(geojson=_lesotho(), locations=["LSO"], z=[1], colorscale=[[0, NEIGHBOUR_LAND], [1, NEIGHBOUR_LAND]],
                                showscale=False, marker=dict(line=dict(width=0)), hoverinfo="skip", meta="shadow"))

    # municipalities, coloured by their province's value (one trace per colour step)
    table = geo["table"].join(province_values, on="province")
    table["step"] = [int(np.searchsorted(edges, v)) if pd.notna(v) else 0 for v in table["value"]]
    table["colour"] = [_lighten(HEAT_RAMP[s], 0.55) if focus and p != focus else HEAT_RAMP[s]          # neighbours: same shade, softer
                       for p, s in zip(table["province"], table["step"])]
    for colour, part in table.groupby("colour"):
        hover = [f"<b>{r.province}</b><br>{r.line1}<br>{r.line2}<br><span style='font-size:11px'>{r.municipality} municipality · "
                 f"{'click to zoom in' if r.province != focus else 'zoomed in'}</span>" for r in part.itertuples()]
        fig.add_trace(go.Choropleth(geojson=geo["geojson"], locations=part["code"], z=[1] * len(part),
                                    colorscale=[[0, colour], [1, colour]], showscale=False, text=hover,
                                    hovertemplate="%{text}<extra></extra>", customdata=part["province"],
                                    marker=dict(line=dict(color="white", width=0.4)), meta="municipality",
                                    selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))

    # province borders: dashed; when zoomed in, the neighbours' borders are lighter and the chosen one's darker and thicker
    others = {k: v for k, v in geo["borders"].items() if focus and k != focus}
    if others:
        fig.add_trace(go.Scattergeo(lon=sum((v[0] for v in others.values()), []), lat=sum((v[1] for v in others.values()), []),
                                    mode="lines", line=dict(color=NEIGHBOUR_BORDER, width=1.2, dash="dash"), hoverinfo="skip",
                                    showlegend=False, meta="border"))
    main = {k: v for k, v in geo["borders"].items() if not focus or k == focus}
    fig.add_trace(go.Scattergeo(lon=sum((v[0] for v in main.values()), []), lat=sum((v[1] for v in main.values()), []),
                                mode="lines", line=dict(color="#282826", width=2.4 if focus else 1.8, dash="dash"), hoverinfo="skip",
                                showlegend=False, meta="border"))

    # warning rings, universities, protests (all clickable: they select the university)
    if len(rings):
        fig.add_trace(go.Scattergeo(lon=rings["lon"], lat=rings["lat"], customdata=rings["university_id"], text=rings["hover"],
                                    mode="markers", marker=dict(symbol="circle-open", size=24, color=SASRIA_GOLD, line=dict(width=3)),
                                    hovertemplate="%{text}<extra></extra>", showlegend=False, meta="university",
                                    selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    sizes = np.where(universities["university_id"] == chosen_university, 16, 10)
    fig.add_trace(go.Scattergeo(lon=universities["lon"], lat=universities["lat"], customdata=universities["university_id"],
                                text=universities["hover"], mode="markers",
                                marker=dict(size=sizes, color="white", line=dict(color=INK, width=1.8)),
                                hovertemplate="%{text}<extra></extra>", showlegend=False, meta="university",
                                    selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    if len(pins):
        fig.add_trace(go.Scattergeo(lon=pins["lon"], lat=pins["lat"], customdata=pins["university_id"], text=pins["hover"],
                                    mode="markers", marker=dict(size=pins["size"], color=pins["colour"], line=dict(color="white", width=1.5)),
                                    hovertemplate="%{text}<extra></extra>", showlegend=False, meta="university",
                                    selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))

    # names last, so they sit on top (placed clear of the markers)
    if focus:
        spots = _neighbour_labels(focus, tuple(zip(universities["lon"].round(3), universities["lat"].round(3))))
        lon_range, lat_range, _ = _frame(focus)
        countries = {k: v for k, v in NEIGHBOURS.items() if lon_range[0] < v[0] < lon_range[1] and lat_range[0] < v[1] < lat_range[1]}
        if countries:
            fig.add_trace(go.Scattergeo(lon=[v[0] for v in countries.values()], lat=[v[1] for v in countries.values()],
                                        text=list(countries), mode="text", textfont=dict(size=11, color="#6E6E69"),
                                        hoverinfo="skip", showlegend=False, meta="label"))
        if spots:
            fig.add_trace(go.Scattergeo(lon=[v[0] for v in spots.values()], lat=[v[1] for v in spots.values()], text=list(spots),
                                        mode="text", textfont=dict(size=12, color="#4A4A45", weight=600, shadow=HALO),
                                        hoverinfo="skip", showlegend=False, meta="label"))
    else:
        fig.add_trace(go.Scattergeo(lon=[v[0] for v in LABELS.values()], lat=[v[1] for v in LABELS.values()], text=list(LABELS),
                                    mode="text", textfont=dict(size=[v[2] for v in LABELS.values()], color=INK, weight=700, shadow=HALO),
                                    hoverinfo="skip", showlegend=False, meta="label"))
        fig.add_trace(go.Scattergeo(lon=GAUTENG_POINTER[0], lat=GAUTENG_POINTER[1], mode="lines", line=dict(color=INK, width=1.2),
                                    hoverinfo="skip", showlegend=False, meta="label"))
        fig.add_trace(go.Scattergeo(lon=[GAUTENG_LABEL[0]], lat=[GAUTENG_LABEL[1]], text=["Gauteng"], mode="text",
                                    textposition="middle left", textfont=dict(size=12, color=INK, weight=700, shadow=HALO),
                                    hoverinfo="skip", showlegend=False, meta="label"))
        fig.add_trace(go.Scattergeo(lon=[v[0] for v in NEIGHBOURS.values()], lat=[v[1] for v in NEIGHBOURS.values()],
                                    text=list(NEIGHBOURS), mode="text", textfont=dict(size=10, color="#6E6E69"),
                                    hoverinfo="skip", showlegend=False, meta="label"))

    fig.update_geos(visible=False, projection_type="mercator", lonaxis_range=lon_range, lataxis_range=lat_range,
                    projection_minscale=1, projection_maxscale=1, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(height=500, margin=dict(l=0, r=0, t=0, b=0), dragmode=False, showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", hoverlabel=dict(bgcolor="white", font=dict(color=INK, size=13)),
                      clickmode="event+select")
    return fig


def click(event, figure_: go.Figure) -> dict:
    """Turn a click on the map into {"province": …} or {"university": …}; {} when nothing usable was clicked."""
    try:
        points = event.selection.points if event else []
    except AttributeError:
        return {}
    if not points:
        return {}
    point = points[0]
    trace = figure_.data[point.get("curve_number", -1)] if 0 <= point.get("curve_number", -1) < len(figure_.data) else None
    role = getattr(trace, "meta", None)
    if role == "university":
        index = point.get("point_index", point.get("point_number"))
        if index is not None:
            return {"university": str(trace.customdata[index])}
    if role == "municipality" or point.get("location"):
        code = point.get("location")
        table = _geo()["table"].set_index("code")
        if code in table.index:
            return {"province": table.loc[code, "province"]}
    return {}
