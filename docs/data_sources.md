# Research sources

## P0-B local source inventory

The P0-B inventory is a snapshot of local evidence on 16 December 2026. The project owner must supply authorized source copies. No external collection was performed during P0-B.

| Source | Local location | Use |
|---|---|---|
| RTFF automatic rain gauges | `Datasets/raw/rtff/arg/<station>/` | Individual daily totals and 24 labelled slots where present. Four project stations. |
| RTFF reservoirs | `Datasets/raw/rtff/reservoir/<id>/` | Five reservoirs, with separate source date and clock labels. |
| Historical Chennai rainfall | `Datasets/raw/rainfall/*.csv` | One independent CSV, parsed coverage 1993-03-03 through 2023-12-26. The filename suggests an earlier start. |
| Acquisition evidence | `Datasets/raw/rtff/{arg,reservoir}/_manifest.csv` | Per-tile requests, bytes, rows and recorded fetch timestamps. |
| Other local material | Other raw assets and `knowledge_base/**/*.pdf` | P0-B recorded file inventory only. Separate studies and policy search are described below. |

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

## Phase II-A policy register · 18 December 2026

The [policy register](../manifests/policy.json) identifies the five restricted files from the [P0-D inventory](../manifests/assets.csv). Rendered title pages were checked locally. The IDs and pagination refer to the reviewed bytes.

| ID | Document identity | PDF title page | PDF pages |
|---|---|---:|---:|
| GZ | Tamil Nadu Government Gazette Extraordinary No. 221 | 1 | 1 |
| GCC | Greater Chennai Corporation, City Disaster Management Perspective Plan 2025 | 3 | 805 |
| NF | NDMA, Management of Floods | 2 | 168 |
| NU | NDMA, Management of Urban Flooding | 3 | 190 |
| TN | Tamil Nadu, State Disaster Management Perspective Plan 2018–2030 | 3 | 202 |

**Conflicting metadata.** The local GCC filename `Perspective Plan 2018-2030.pdf` differs from the year on PDF pages 1 and 3. Citations use the document title and carry the unchanged filename separately. A different file contains the state plan. Document identity and page counts are supported by the local copies. Currency, supersession, applicability, original acquisition dates and rights to distribute remain unverified. The [retrieval guide](policy_rag.md) records exclusions and coverage.

## Phase II-B source boundary

The answer path uses the same five reviewed documents and the same normalized snapshot as search. The local model only selects numbered statements. It supplies no additional source evidence. The [answer evaluation](answer-evaluation.json) uses privately checked PDF locators from the [development](../tests/fixtures/policy_answers.json) and [challenge](../tests/fixtures/policy_answer_challenge.json) question sets. No new remote data, government source, model training data or rainfall observation was collected.

## Phase II-C source boundary

Only the five registered policy documents can supply evidence for the [explanation service](policy_explanations.md). A model's proposed wording, vote or agreement with a second reading is not an additional document. The [new evaluation fixture](../tests/fixtures/policy_explanation_challenge.json) contains questions and reference locators on different target pages from the two II-B answer sets. Its authors used the local collection. The [model trial](../tests/fixtures/policy_model_trial.json) uses synthetic examples, excluded from the search index. The [model comparison](model-comparison.json) identifies the local weights and test conditions separately from the evidence register.

## Phase II-D source boundary · 23 December 2026

The register still covers the identical five authorized local PDFs. The [scan plan](../manifests/policy-quality.json) selects previously unindexed text on these physical pages. A selection describes a crop or heading only.

| Document code | Pages and coverage |
|---|---|
| GCC | Cover 1 and preface regions 5–6. The helpline region is excluded. |
| NF | Cover 1 and selected table content on 45. |
| NU | Cover 1. |
| TN | Cover 1, selected table cells on 2, contents on 5 and map headings on 16, 18, 20, 21, 22, 23, 32 and 201. |
| GZ | No supplemental scans. Its native text remains available. |

The 17 additions recover eight previously blank, eight short and one unreadable page for discovery. The remaining exclusions are 22 blank, seven short and 323 contact pages. No inferred map features or missing table values were added. A map title does not validate a geographic relationship. Coverage counts pages with selected searchable text, including partial pages.

[The question set](../tests/fixtures/policy_crosscheck_challenge.json) gives locators and digests for archive targets. Synthetic assessment examples are fictional tests. They supply no new source evidence. No revised publication, outside factual reference, acquisition timestamp, redistribution grant or independent expert finding entered the archive.
