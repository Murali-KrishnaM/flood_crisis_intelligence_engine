# P0-B quality report

Checked 16 December 2026 on the local Phase I checkout at `03515bd` with P0-A and P0-B working changes. The [aggregate report](p0b-quality.json) identifies the audit time, schema version and SHA-256 of the 19 generated tables. Detailed records remain local under `Datasets/audits/p0b/`. See [source IDs](data_sources.md) and [provenance](data_provenance.md).

## Verified observations

All findings in this table were checked on the date and data version above. Locations are relative to the review output directory unless a raw path is given.

| Claim | Evidence and location | Assessment |
|---|---|---|
| 968 gauge and 710 reservoir manifest entries match byte sizes and decoded row counts | `files.csv`, `manifest_data_row`, `declared_bytes` and `declared_rows` against local values | Supported |
| The manifests include every local date-named tile | `files.csv`, four `unlisted_tile` rows under nested `tiles/` directories, seven observation records in total | Contradicted |
| There are 69 negative source slots across three stations | `negative_hours.csv`, each pointer checked in its raw JSON tile. NIOT 37, Anna University 26, Taramani 6 | Supported |
| Negative slots occur in 55 source day records and 51 distinct station-dates | `arg_days.csv`, `hour_negative` and distinct keys in `negative_hours.csv` | Supported |
| 62 negative slots remain after exact repeated days are consolidated | `canonical_rainfall.csv`, negative `rainfall_value` with empty `analytical_rainfall` | Supported |
| NIOT has a −0.2 daily total and two negative slots on 2023-02-07 | `rtff_arg:ARG_NIOT_Pallikaranai`, tile `2023-02-07_2023-02-14.json`, index 0 | Supported |
| All 8,913 retained reservoir labels are parseable | `canonical_reservoir.csv`, independent parsing of date and time, per-reservoir order check | Supported |
| Eight reservoir/timestamp keys have competing versions | `reservoir_conflicts.csv`, 16 retained records. The older processed total of 21 includes five `_meta` rows | Supported |
| Cholavaram's unusual source value is present in raw JSON | `rtff_reservoir:Cho001`, `2023-04-04_2023-04-11.json`, index 4, `waterlevel` | Supported |
| Historical input contains 21,416 records and 1,397 repeated station-date keys | `historical_rows.csv` and `historical_duplicate_report.csv`, original four fields and row numbers reconciled | Supported |
| 86 historical conflicts encompass 175 records, all withheld | `historical_conflicts.csv` and anti-join against `historical_analytical.csv` | Supported |

## Reconciliation

The inventory covers 1,774 raw files and five local policy PDFs, grouped into 31 sources. Only date-named RTFF tile files feed the two RTFF processors in this audit. Four unlisted tiles include three empty arrays and one seven-row Anna University tile. Their acquisition timestamps are unknown. All seven observations recur in the listed data. No acquisition timestamp was borrowed.

- **Gauges.** There are 6,067 source days, 145,608 hourly fields and 8,802 null fields. Consolidating 823 duplicate days leaves 5,244 distinct station-days and 125,856 slots. One negative daily field leaves 5,243 eligible station-day totals. Negative hourly values were preserved in the audit. Seven repeated negative slots explain the difference between 69 and 62.
- **Reservoirs.** 8,930 source observations minus 17 identical copies leave 8,913 retained observations over 8,905 distinct reservoir/timestamp keys. All eight disputed keys have two versions. The 10 metadata records in the original canonical CSV were excluded from observation counts.
- **Historical CSV.** There are 1,311 exact duplicate groups and 86 conflicting groups. The 1,361 repeated full rows comprise 1,358 later copies in matching groups plus three copies inside conflicts. Thus 21,416 − 1,358 − 175 = **19,883 eligible station-dates**. Counting all 1,361 copies and then subtracting every conflict would subtract three rows twice.

## Reservoir chronology and investigation

Every source observation in the five reservoir series has a date field with a midnight component and a separate time label. The latter determines the clock. Preserve both. Parse 12-hour AM/PM or 24-hour H:MM labels, optionally with seconds. Midnight maps to 00:00 and noon to 12:00. Reject missing, malformed or conflicting clock labels. No timezone is attached. The [API](flask_api.md) applies the cutoff before selecting the latest timestamp for each reservoir.

| Source calendar time | Affected reservoir IDs |
|---|---|
| 2022-12-14 16:00 | Cho001, RD001, TNCH-07-T0726 |
| 2023-12-05 12:00 | Cho001, Po001, RD001, TNCH-07-T0726 |
| 2023-12-05 14:00 | Po001 |

At a conflicting latest timestamp, all four numeric fields are withheld. No version wins by file order and no older observation is substituted. A later unambiguous measurement can be displayed after its own timestamp. Both original rows remain in the audit.

Cholavaram at 06:00 on 7 April 2023 has `1947.88174337092` in the original source string. The adjacent 06:00 readings are approximately 19.478817 and 19.469674. The evidence supports a review flag for this specific record. The service withholds its water level, keeps its raw value and serves its other measurements. No rescaling, general outlier rule or physical limit was inferred.

## Unresolved evidence

| Claim | Assessment | Reason |
|---|---|---|
| Negative rainfall represents a particular correction, sensor fault or other process | Unverified | Source semantics absent |
| Reservoir value can be corrected or one competing version is authoritative | Unverified | No source revision record or authoritative correction |
| The acquisition timezone, observation timezone and physical units are established | Unverified | Manifest and measurement labels do not establish these facts |
| Collector code identifies the original request for every file | Partially supported | Endpoint templates are present. Complete per-file request logs are unavailable |
| Local hashes establish original bytes at acquisition or redistribution rights | Unverified | No original acquisition hashes or license evidence were established |

No values were imputed, no hydrological conversions were made and no prediction or trigger parameters changed.

## P0-C follow-up

The [measurement dictionary](measurement_dictionary.md) assesses the public display evidence, unresolved interval and the 220 differences on complete readings. The [spatial assessment](gis_and_hydrology.md) adds 86 geometry exceptions, an ordered duplicate layer and three old-label discrepancies. Results remain in separate local audits. No P0-B row, field, hash or original quality decision was replaced.
