"""South Africa maps: no street map underneath, just the provinces (like the majorities-at-risk dashboard).

- locked_view: the map cannot be dragged, scrolled or zoomed away from South Africa
- province_view: the locked view for the whole country or one province
- outline / label layers: dark province borders and province names placed clear of the university dots
"""
import json
import math
import urllib.parse

import numpy as np
import pydeck as pdk

from . import artifacts as art

INK_RGB = [0, 0, 0]
BORDER_RGB = [40, 40, 38]
NATIONAL = (-29.0, 25.3, 4.5)            # latitude, longitude, zoom
MAP_PIXELS = (620, 470)                  # smallest map size we design for (1024-wide screen): used to fit a province

# Label spots worked out once from the province shapes and the university locations (national view):
# each sits inside its province, clear of the borders and at least 17 px from every university (room for a warning ring).
# (latitude, longitude, font size, text anchor)
PROVINCE_LABELS = {
    "Limpopo": (-24.06, 28.21, 12, "middle"),
    "North West": (-26.42, 25.18, 12, "middle"),
    "Free State": (-27.9, 27.55, 12, "middle"),
    "Northern Cape": (-29.53, 22.0, 12, "middle"),
    "Western Cape": (-33.59, 21.31, 12, "middle"),
    "Eastern Cape": (-31.78, 26.49, 12, "middle"),
    "KwaZulu-Natal": (-28.08, 31.07, 10, "middle"),
    "Mpumalanga": (-26.57, 29.69, 10, "middle"),
    "Gauteng": (-24.35, 26.15, 11, "end"),        # too small for a label inside: placed outside with a pointer line
}
GAUTENG_POINTER = [[26.25, -24.45], [27.55, -25.6]]      # [lon, lat] from the label to Gauteng's north-west edge
NEIGHBOURS = {"Lesotho": (-29.55, 28.25), "Eswatini": (-26.52, 31.47)}
# An empty map style: no street map, no tiles, transparent behind South Africa. Streamlit adds its own street map
# when no style is given, and pydeck only takes a style object for Mapbox, so the empty style is passed inline as a data link.
BLANK_STYLE = "data:application/json;charset=utf-8," + urllib.parse.quote(json.dumps(
    {"version": 8, "sources": {}, "layers": [{"id": "background", "type": "background", "paint": {"background-color": "rgba(0,0,0,0)"}}]}))


def locked_view(latitude: float, longitude: float, zoom: float, pitch: float = 0, bearing: float = 0):
    """Return (views, view_state) for pdk.Deck: the map stays exactly where it is put."""
    state = pdk.ViewState(latitude=latitude, longitude=longitude, zoom=zoom, min_zoom=zoom, max_zoom=zoom,
                          pitch=pitch, bearing=bearing, min_pitch=pitch, max_pitch=pitch)
    return [pdk.View(type="MapView", controller=False)], state


def province_polygons() -> list[dict]:
    """One row per polygon ring: {province, polygon} (outer rings; Lesotho is a gap, as in reality)."""
    rows = []
    for feature in art.provinces_geojson()["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        rows += [{"province": feature["properties"]["province"], "polygon": polygon[0]} for polygon in polygons]
    return rows


def _mercator_y(lat: float) -> float:
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def province_view(province: str | None) -> tuple[float, float, float]:
    """(latitude, longitude, zoom) that fits the whole country or one province into the map."""
    if not province:
        return NATIONAL
    points = np.array([p for row in province_polygons() if row["province"] == province for p in row["polygon"]])
    (lon0, lat0), (lon1, lat1) = points.min(0), points.max(0)
    span_x = (lon1 - lon0) * 1.25
    span_y = (_mercator_y(lat1) - _mercator_y(lat0)) * 1.25
    zoom_x = math.log2(MAP_PIXELS[0] * 360 / (512 * span_x))
    zoom_y = math.log2(MAP_PIXELS[1] * 360 / (512 * span_y))
    centre_lat = math.degrees(2 * math.atan(math.exp(math.radians((_mercator_y(lat0) + _mercator_y(lat1)) / 2))) - math.pi / 2)
    return centre_lat, (lon0 + lon1) / 2, min(zoom_x, zoom_y, 8.0)


def outline_layer(width_px: float = 1.6) -> pdk.Layer:
    rows = [{"path": row["polygon"]} for row in province_polygons()]
    return pdk.Layer("PathLayer", rows, get_path="path", get_color=BORDER_RGB, get_width=width_px, width_units="'pixels'",
                     width_min_pixels=1, joint_rounded=True, pickable=False)


def label_layers(skip: str | None = None) -> list[pdk.Layer]:
    """Province names (black with a white halo), neighbour names in grey, and Gauteng's pointer line."""
    rows = [{"text": name, "position": [lon, lat], "size": size, "anchor": anchor}
            for name, (lat, lon, size, anchor) in PROVINCE_LABELS.items() if name != skip]
    neighbours = [{"text": name, "position": [lon, lat]} for name, (lat, lon) in NEIGHBOURS.items()]
    layers = [pdk.Layer("TextLayer", rows, get_position="position", get_text="text", get_size="size", size_units="'pixels'",
                        get_color=INK_RGB, get_text_anchor="anchor", get_alignment_baseline="'center'",
                        font_weight=700, font_family="'Source Sans Pro, Segoe UI, Arial, sans-serif'",
                        font_settings={"sdf": True}, outline_width=3, outline_color=[255, 255, 255, 255], pickable=False),
              pdk.Layer("TextLayer", neighbours, get_position="position", get_text="text", get_size=10, size_units="'pixels'",
                        get_color=[110, 110, 105], get_alignment_baseline="'center'", font_family="'Source Sans Pro, Segoe UI, Arial, sans-serif'",
                        pickable=False)]
    if skip != "Gauteng":
        layers.append(pdk.Layer("PathLayer", [{"path": GAUTENG_POINTER}], get_path="path", get_color=INK_RGB, get_width=1.2,
                                width_units="'pixels'", pickable=False))
    return layers
