# Ward 177 geography and historical evidence

P0-C spatial audit v1, checked 17 December 2026. The [source register](p0c/sources.json) identifies public captures G1–G18 and their retrieval dates. The [spatial report](p0c/spatial.json) identifies local file hashes, coordinate bounds, per-layer quality and software versions. All findings apply to those versions.

## Which boundary was checked

**GEO1 · Supported.** The [Greater Chennai Corporation ward index](https://www.chennaicorporation.gov.in/gcc/delimited_ward/) links the Tamil Nadu Government Gazette Extraordinary No. 408, dated 14 December 2018. Notification VI(2)/160(a-3)/2018, [page 183](https://www.chennaicorporation.gov.in/gcc/delimited_ward/pdf/2018_delimitation.pdf#page=183), describes Ward 177, including the IIT compound and MRTS segments. Page 184 describes Ward 178. G1 is a draft only. The five final Zone 13 maps explicitly reference that gazette. Their old/new division tables were inspected visually.

**GEO2 · Supported for the captured geometry.** The [GCC polygon layer](https://gisgcc.chennaicorporation.gov.in/server/rest/services/GCCPublic/GCC_AdminBoundary/MapServer/4) identifies `Ward_Boundary`, service item `53cd1b287dad455da78c8c2b0cbb4abe`, native WGS 84 / UTM zone 44N (EPSG:32644). G11 returned one closed clockwise exterior for each of 177 and 178, object IDs 7 and 3. Their interiors are disjoint. They share 1,407.61 m of boundary. Ward 177 has a projected area of 2,780,309 m². These are geometry measurements only.

G12 independently requests the same layer over the projected envelope covering all 29 focus-labelled points. All 17 returned interiors are disjoint and the two repeated focus features agree with G11. This is a query consistency check on a single service. The 2018 map comparison below supplies separate cartographic evidence from the same publisher.

| New ward and final map | Old divisions listed in the map table | Intersection / union with service | Maximum control fit residual, m | Discrete Hausdorff distance, m |
|---|---|---:|---:|---:|
| [175](https://www.chennaicorporation.gov.in/gcc/delimited_ward/DELIMITED_WARD_MAPS_OF_GCC/FINAL_Z13_WARD_175_2018.pdf) | Part of 177 | 99.59053% | 0.355 | 19.69 |
| [176](https://www.chennaicorporation.gov.in/gcc/delimited_ward/DELIMITED_WARD_MAPS_OF_GCC/FINAL_Z13_WARD_176_2018.pdf) | Parts of 177, 178 | 99.86283% | 0.290 | 1.22 |
| [177](https://www.chennaicorporation.gov.in/gcc/delimited_ward/DELIMITED_WARD_MAPS_OF_GCC/FINAL_Z13_WARD_177_2018.pdf) | Parts of 177, 178, 179 | 99.94731% | 0.089 | 1.16 |
| [178](https://www.chennaicorporation.gov.in/gcc/delimited_ward/DELIMITED_WARD_MAPS_OF_GCC/FINAL_Z13_WARD_178_2018.pdf) | Parts of 179, 180 | 99.95443% | 0.284 | 1.58 |
| [179](https://www.chennaicorporation.gov.in/gcc/delimited_ward/DELIMITED_WARD_MAPS_OF_GCC/FINAL_Z13_WARD_179_2018.pdf) | 181 and part of 176 | 99.97138% | 0.363 | 0.73 |

`scripts/ward_boundary.py` reads only the reviewed, hash-matched ArcMap files. It checks projected WKT and viewport control order, projects the four geographic controls and fits an affine transformation by least squares. It compares the closed ward clipping path immediately after the page clip with the corresponding service polygon. The discrete distance uses GEOS on the two projected geometries. Control residuals describe the transformation fit. They cannot bound survey error. Map simplification, clipping and spatial edits can all contribute to the differences. Ward 175 shows the largest difference.

**GEO3 · Unverified and BLOCKED.** The portal item G10 records creation and modification on 12 July 2025 UTC. The feature layer has no legal effective-date field. Polygon agreement with the 2018 map supports use as a dated research comparison. It does not establish which legal boundaries applied in 2015 or certify an unchanged boundary today. A dated release history and amendment check are required. No licensing grant was established.

## Historical hotspot cross-check

**GEO4 · Supported for file labels and point-in-polygon results.** `Chennai 2015 GCC Area Flood Hotspots.kml` has 327 usable points. The source `ward` attribute is preserved. Transform KML longitude and latitude to EPSG:32644, test strict polygon containment and emit a separate boundary result for touches. Multiple map matches are ambiguous. There were no ambiguous or edge cases here.

| Source label | Points | New 175 | New 176 | New 177 | New 178 | New 179 |
|---|---:|---:|---:|---:|---:|---:|
| 177 | 26 | 9 | 14 | 1 | 0 | 2 |
| 178 | 3 | 0 | 2 | 1 | 0 | 0 |

In the reverse direction, **17** points fall inside 177. Their original labels are 177 (1), 178 (1), 179 (14) and 180 (1). Three points fall inside 178, two labelled 179 and one labelled 180. The other 307 fall outside both. All 327 have exactly one output row. The 47 distinct points either labelled 177/178 or inside those two polygons received the additional G12 and final-map check. Both geometries gave the same ward for all 47.

**GEO5 · Partially supported.** The old/new tables allow old 177 to contribute to the new 175, 176 and 177. This is compatible with 24 of 26 labels at division level. The map for new 179 does not list old 177. One-based placemarks 277 and 278 require investigation. Placemark 96 is labelled 180 inside new 177, also absent from the listed old parts. These are three apparent discrepancies. A listed old division does not validate a point's original membership. The claim of unchanged ward numbering for all 26 is **Contradicted**. Label vintage, raw observation authority and any corrections remain **BLOCKED**. `hotspots.csv` retains labels, file, ordinal, focus overlay, context ward, map result and table compatibility. Blank context columns indicate a point outside this assessment.

## Station geography

**GEO6 · Supported for archived coordinates.** All four `arg_layer_*.json` snapshots declare EPSG:3857. Each contains one matching point per project `argid`. Reverse transformation agrees with its properties and `Datasets/metadata/stations.csv` within 0.000001 degree on each axis. The tolerance checks numeric agreement only. Coordinates match across captures. The station CSV alone cannot establish a datum. Shapely distances use EPSG:32644 after transformation with pyproj, with both inputs in metres.

| Station | Service and 2018 map | Distance to closed 177 polygon, m | Distance to 177 centroid, m |
|---|---|---:|---:|
| CHN13Z178WG | Inside 177 | 0 | 717.2 |
| CHN_TARAMANI | Inside 178 | 1,348.6 | 2,434.1 |
| ARG_NIOT_Pallikaranai | Outside both | 2,572.9 | 3,941.0 |
| Anna_University | Outside both | 2,966.6 | 4,117.9 |

The first station retains the name `Z 13 Velachery (W 178)`. It plots 208.6 m inside the 177 boundary. An older naming convention is plausible given G6, but the naming date and reason are unknown. Both distance orderings give the same nearest station and pair. [Station experiments](model_training_evaluation.md) evaluate those choices and omission of the nearest station without distance weights. A geometric centroid is a reference point only. Location alone does not establish rainfall representativeness.

## KML quality and duplicate handling

**GEO7 · Supported.** The 13 files declare the KML 2.2 namespace. [OGC KML coordinate order and Annex B](https://docs.ogc.org/is/12-007r2/12-007r2.html), checked 16–17 December, support longitude then latitude, horizontal WGS 84 (`OGC:CRS84`). Optional altitude is checked for finiteness and excluded from XY analysis. The broad 79–81°E, 12–14°N screen catches swapped axes. It is a study input check only.

Of 24,475 placemarks, 24,389 pass the two-dimensional geometry checks. No missing or empty geometry was found. The 86 exceptions comprise 46 ring self-intersections, six other self-intersections, two insufficient-point cases and 32 nonstandard boundary structures. The hazard layer contributes 65 exceptions. The 5, 10, 25, 50, 100 and 200 year layers contribute 6, 5, 1, 3, 2 and 4 respectively. No geometry was repaired. `geometry_issues.csv` retains file, ordinal and reason. The crowdsourced layer contains lines despite its name. Multi-part polygons are checked as a whole, including holes. This screen does not certify KML schema conformance or hazard methodology.

**GEO8 · Supported for sequence equality.** Both `GCC Stagnation Locations in 2015.kml` and `Chennai Flooding Points in 2015.kml` contain the same 753 XY positions in the same order. The SHA-256 comparison uses ordered pairs of big-endian binary64 numbers on completely valid, single-point layers. The lexicographically first relative path represents the sequence. Same-ordinal source records remain linked through the representative path. Only the representative contributes to the layer-adjusted count of 23,722, which still includes the 86 flagged records. No source or within-layer observation is deleted. Matching coordinates cannot establish independent events, attribute equivalence or shared acquisition history.

## Hydrological limits

**GEO9 · Unverified and BLOCKED.** No verified terrain surface, vertical reference, drainage network direction, outfall linkage, reservoir routing, return-period method or present flood observation has been established. No flood susceptibility, present conditions, connectivity or warning status follows from these overlays. The dashboard remains schematic. [Reproduction and local assets](reproducibility.md) describe offline use.
