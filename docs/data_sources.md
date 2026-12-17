# Research sources

## P0-B local source inventory

The P0-B inventory is a snapshot of local evidence on 16 December 2026. The project owner must supply authorized source copies. No external collection was performed during P0-B.

| Source | Local location | Use |
|---|---|---|
| RTFF automatic rain gauges | `Datasets/raw/rtff/arg/<station>/` | Individual daily totals and 24 labelled slots where present. Four project stations. |
| RTFF reservoirs | `Datasets/raw/rtff/reservoir/<id>/` | Five reservoirs, with separate source date and clock labels. |
| Historical Chennai rainfall | `Datasets/raw/rainfall/*.csv` | One independent CSV, parsed coverage 1993-03-03 through 2023-12-26. The filename suggests an earlier start. |
| Acquisition evidence | `Datasets/raw/rtff/{arg,reservoir}/_manifest.csv` | Per-tile requests, bytes, rows and recorded fetch timestamps. |
| Other local material | Other raw assets and `knowledge_base/**/*.pdf` | File inventory only. No geographic validation, document ingestion or policy claims. |

RTFF stations are Anna University, Taramani, CHN13Z178WG and ARG_NIOT_Pallikaranai. The station label for CHN13Z178WG references Ward 178. The station set does not establish Ward 177 coverage. The reservoir identifiers are RD001, Cho001, Po001, TK-001 and TNCH-07-T0726. The application selects these identifiers explicitly.

The source of an observed record is its file plus its row or JSON-array index. The [provenance contract](data_provenance.md) describes links and unknowns. The [quality report](data_quality.md) reconciles duplicate rows, conflicts and exceptions.

## P0-C geography and measurement evidence

The [source register](p0c/sources.json) records exact URLs, publisher, retrieval day, byte count and SHA-256 for 20 local captures. [Source handling](data_provenance.md) explains how to check them. Rights to redistribute the source files are **unknown**. These additional references are separate from the original inventory.

| IDs | Material and scope | Assessment on 17 December 2026 |
|---|---|---|
| G1–G5 | GCC draft, Gazette 408, [official ward selection](https://www.chennaicorporation.gov.in/gcc/delimited_ward/) and links for 177/178 | **Supported** for the 2018 notification and publication trail. The draft carries no final authority. |
| G6–G7, G13–G18 | Five [final maps](gis_and_hydrology.md), including links for adjacent 175, 176 and 179 | **Supported** for dated outlines and printed old/new tables |
| G8–G12 | [GCC public layer](https://gisgcc.chennaicorporation.gov.in/server/rest/services/GCCPublic/GCC_AdminBoundary/MapServer/4), item metadata and two polygon queries | **Supported** for geometry and projected CRS. **Unverified** for the service's legal effective date. |
| R1–R2 | [RTFF home display](https://chennaifloodmonitor.tn.gov.in/HomePage/Index) and [historical display](https://chennaifloodmonitor.tn.gov.in/HomePage/Dashboard) | **Partially supported** for presentation semantics. See the [dictionary](measurement_dictionary.md) for field-level limits. |
| Local layers | `Datasets/raw/flood/**/*.kml`, `Datasets/raw/rtff/arg/_meta/arg_layer_*.json` and `Datasets/metadata/stations.csv` | **Supported** for [file integrity and spatial results](p0c/spatial.json). **Unverified** for original survey accuracy and KML methodology. |

On 17 December 2026, candidate OpenCity listings for [Chennai rainfall](https://data.opencity.in/dataset/chennai-rainfall-data), [2015 floods](https://data.opencity.in/dataset/chennai-floods-2015-data) and [flooding layers](https://data.opencity.in/dataset/chennai-flooding-data) returned HTTP 403 on direct retrieval. They are **Unverified** leads only. No file match, original source attribution, unit, licence or redistribution permission is inferred from similar names. No independent historical lake archive or field-specific RTFF calibration specification was established.

The OGC standard linked in [geography](gis_and_hydrology.md), IMD and RTFF background linked in the [dictionary](measurement_dictionary.md) are contextual references. Their linked dates and publishers identify the scope checked. No copies of policies or third-party records are distributed with this assessment.
