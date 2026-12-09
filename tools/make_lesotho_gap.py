"""One-off: derive Lesotho's outline as the hole left inside South Africa's provinces, so the map can draw it as land.

Run:  uv run --with shapely python tools/make_lesotho_gap.py   (shapely is only needed here, not by the dashboard)
Writes data/geo/lesotho_gap.geojson, with its rings wound the same way as the municipalities file (which Plotly fills correctly).
"""
import json
import pathlib

from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

GEO = pathlib.Path(__file__).resolve().parents[1] / "data" / "geo"
provinces = json.loads((GEO / "za_provinces_simplified.geojson").read_text())
country = unary_union([shape(f["geometry"]).buffer(0.02) for f in provinces["features"]]).buffer(-0.02)
holes = [Polygon(ring) for part in getattr(country, "geoms", [country]) for ring in part.interiors]
lesotho = max(holes, key=lambda p: p.area)


def signed_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


municipalities = json.loads((GEO / "za_municipalities.geojson").read_text())
sample = municipalities["features"][0]["geometry"]
sample_ring = sample["coordinates"][0] if sample["type"] == "Polygon" else sample["coordinates"][0][0]
ring = [list(p) for p in lesotho.exterior.coords]
if (signed_area(ring) > 0) != (signed_area(sample_ring) > 0):
    ring = ring[::-1]
feature = {"type": "Feature", "id": "LSO", "properties": {"name": "Lesotho"}, "geometry": {"type": "Polygon", "coordinates": [ring]}}
(GEO / "lesotho_gap.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}))
print(f"Lesotho gap: {len(ring)} points, area {lesotho.area:.2f} sq degrees, centre {lesotho.centroid.x:.2f}, {lesotho.centroid.y:.2f}")
