# Map boundaries (base-map layers, not analysis data)

- `za_provinces.geojson` + `meta.json`: geoBoundaries ZAF ADM1 (OCHA ROSEA / Municipal Demarcation Board), CC BY 3.0 IGO. Used by the small university map.
- `za_municipalities.geojson`, `za_provinces_simplified.geojson`: Municipal Demarcation Board boundaries via the Humanitarian
  Data Exchange (cod-ab-zaf, CC BY-IGO), simplified for the web. Copied unchanged from the team's own
  dirisa-wits-majorities-at-risk-2026 dashboard (`data/`), which builds them with its `prepare_data.py`.
  Used by the Protest Watch map. Councils are only drawn; no council-level data is used.
- `lesotho_gap.geojson`: Lesotho's outline, derived from the gap inside the provinces above by `tools/make_lesotho_gap.py`,
  so the map can draw Lesotho as land.
