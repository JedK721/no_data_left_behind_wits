"""Work out where each province name goes on the national Protest Watch map (lib/sa_map.LABELS).

Each name goes as close as possible to its province's centre (the centre of its area), subject to:
- the name stays inside the province (its middle, and all but the last few pixels at each end),
- it keeps clear of every university dot and its warning ring,
- it does not touch any other name (including Lesotho, Eswatini, and Gauteng's name and pointer line).
Run after the boundaries or university locations change:  .venv/bin/python tools/place_labels.py
"""
import json
import math
import pathlib

import numpy as np
import pandas as pd
from matplotlib.path import Path

ROOT = pathlib.Path(__file__).resolve().parents[1]
PX = 30.1                       # pixels per degree on the national map (measured from a screenshot)
CHAR = {13: 7.6, 11: 6.5}       # average bold character width in pixels
RING = 12 + 3                   # warning ring radius + gap, pixels


def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def unmerc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


provinces = json.loads((ROOT / "data/geo/za_provinces_simplified.geojson").read_text())
unis = pd.read_parquet(ROOT / "artifacts/universities.parquet")
dots = np.c_[unis["lon_approx"], [merc(v) for v in unis["lat_approx"]]]
sizes = {"KwaZulu-Natal": 11, "Mpumalanga": 11}
placed = {}
# fixed names already on the map: Eswatini, Lesotho (10 px grey), Gauteng (written leftwards from its point) and its pointer line
for text, lon, lat, size, anchor in [("Eswatini", 31.5, -26.85, 10, "middle"), ("Lesotho", 28.25, -29.55, 10, "middle"),
                                     ("Gauteng", 26.15, -24.35, 12, "end")]:
    w = len(text) * 6.0 * size / 11 / 2 / PX + 3 / PX
    placed[text] = (lon - w if anchor == "end" else lon, merc(lat), w, (size / 2 + 3) / PX)
for i, t in enumerate(np.linspace(0, 1, 12)):
    placed[f"pointer{i}"] = (26.25 + t * (27.55 - 26.25), merc(-24.45 + t * (-25.6 + 24.45)), 3 / PX, 3 / PX)
order = ["Northern Cape", "Eastern Cape", "Western Cape", "Free State", "North West", "Limpopo", "KwaZulu-Natal", "Mpumalanga"]
shapes = {}
for feature in provinces["features"]:
    geometry = feature["geometry"]
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    ring = np.array(max((p[0] for p in polygons), key=len))
    shapes[feature["properties"]["name"]] = np.c_[ring[:, 0], [merc(v) for v in ring[:, 1]]]

for name in order:
    ring = shapes[name]
    path = Path(ring)
    x, y = ring[:, 0], ring[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    area = cross.sum() / 2
    cx, cy = ((x + np.roll(x, -1)) * cross).sum() / (6 * area), ((y + np.roll(y, -1)) * cross).sum() / (6 * area)
    size = sizes.get(name, 13)
    half_w, half_h = (len(name) * CHAR[size] / 2 + 3) / PX, (size / 2 + 3) / PX
    best = None
    for gx in np.arange(cx - 4, cx + 4, 0.02):
        for gy in np.arange(cy - 4, cy + 4, 0.02):
            d = math.hypot((gx - cx) * 1.5, gy - cy)                     # prefer the middle left-to-right (above or below a dot is fine)
            if best and d >= best[0]:
                continue
            if not path.contains_points([(gx, gy), (gx - 0.8 * half_w, gy), (gx + 0.8 * half_w, gy)]).all():   # ends may just touch the border
                continue
            if ((np.abs(dots[:, 0] - gx) < half_w + RING / PX) & (np.abs(dots[:, 1] - gy) < half_h + RING / PX)).any():
                continue
            if any(abs(ox - gx) < half_w + ow + 4 / PX and abs(oy - gy) < half_h + oh + 4 / PX for ox, oy, ow, oh in placed.values()):
                continue
            best = (d, gx, gy)
    placed[name] = (best[1], best[2], half_w, half_h)
    print(f'"{name}": ({best[1]:.2f}, {unmerc(best[2]):.2f}, {size}),   # {best[0] * PX:.0f} px from the centre')
