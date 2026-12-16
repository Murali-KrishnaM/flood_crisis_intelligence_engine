---
name: cie-geospatial
description: "GeoPandas, CRS, spatial analysis and GIS validation. Use for any GeoPandas, shapefile, GeoJSON, GeoPackage, coordinate, distance, area, spatial join or GIS validation work."
---

# GeoPandas, CRS, spatial analysis and GIS validation

## Rules
- Check `gdf.crs` on every input. If it is missing, find the source CRS; do not guess.
- `set_crs` only labels coordinates; `to_crs` transforms them. Do not use one for the other.
- Compute distance, area and buffers in a projected CRS suited to the study area, never in degrees.
- Put both layers in the same CRS before joins or overlays.
- Check for null, empty and invalid geometries. Report repairs (e.g. `make_valid`) and recheck geometry types.
- State the spatial predicate and check row counts before and after joins for duplicates and losses.
- Check bounds are plausible to catch swapped latitude and longitude.

## Done when
- CRS and units stated in the output
- Row counts reconciled
- Known-answer spatial test added for new logic
