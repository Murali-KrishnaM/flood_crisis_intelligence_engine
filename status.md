# CIE project status

**17 December 2026 · Phase I remediation · P0-C awaiting owner review**

P0-A and P0-B are approved. P0-C was verified on `main` at `03515bdae98842764012ba810300c23eb3a3c426` plus the three stages' local changes. The [P0-C engineering report](docs/P0-C-report.md) and [test record](docs/testing.md) cover 227 passing tests, including 54 new ones, and four matching audit runs. [P0-A](docs/P0-A-report.md) and [P0-B](docs/P0-B-report.md) remain historical checkpoints.

| Component | State | Scope and evidence |
|---|---|---|
| P0-A preservation and profiles | VERIFIED | 39 artifact hashes unchanged. Both golden replay windows reproduced. |
| P0-B rainfall eligibility and history | VERIFIED | 69 negative source slots traceable. 21,416 historical rows retained, 19,883 eligible station-dates. |
| P0-B reservoir chronology and provenance | VERIFIED | 8,913 clock labels parsed, eight disputed instants identified. 1,678 manifest entries matched. |
| Measurement dictionary and reconciliation | VERIFIED | Field-level evidence recorded. 220 differences across 3,629 comparable station-days. [Dictionary](docs/measurement_dictionary.md) |
| Measurement semantics and corrections | BLOCKED | Physical units, accumulation endpoints, timezone, availability, negative readings, reservoir datum, conflicts and anomalous value need source evidence. |
| Published ward geometry and coordinates | VERIFIED | Service 177 compared with 2018 map. 99.94731% intersection over union. Four archived gauge positions checked across four captures. [Scope](docs/gis_and_hydrology.md) |
| Historical spatial quality and layer identity | VERIFIED | 24,475 placemarks, 86 exceptions, one duplicated 753-point sequence and three old-label discrepancies recorded. |
| Historical jurisdiction and hydrology | BLOCKED | Exact label vintage, 2015 and current legal applicability, network representativeness, terrain, drainage and return-period methods remain unverified. |
| Rolling classification and station sensitivity | VERIFIED | 600 chronological forecasts, 79 positives, three classifiers and 21 input scenarios. [Evaluation](docs/model_training_evaluation.md) |
| Persistence evaluation | VERIFIED | Demo detected 4 of 48 development sequences. Eight false episodes. Neither profile activated on the 171-day benchmark. [Episodes](docs/trigger_and_replay.md) |
| Operational suitability | BLOCKED | No prospective outcome study, independent geographic validation of coverage or measured release latency. No flood target. |
| Flask dashboard and replay | TESTED | Existing Chromium, Flask and archive checks passed. No P0-C research results feed the dashboard. |
| Policy PDF inventory | IMPLEMENTED | File inventory only. Document authority and completeness unverified. |
| Original replay execution history and redistribution rights | BLOCKED | Original replay commands and source licensing grants remain unavailable. |
| P0-C review | IN PROGRESS | Implementation, local testing and documentation complete. Owner decision pending. |
| P0-D reproducibility and offline acceptance | NOT STARTED | Requires separate authorization and authorized local assets. |
| Phase II | NOT STARTED | Outside remediation scope. |

The model estimates next-day high rainfall stress. The previously examined test contains 171 records, 11 positive labels and eight stress sequences. No test-period tuning, model replacement or trigger change occurred. The schematic dashboard station labels can still clip at some widths. No new component awaits testing. Evidence limits above remain open.

**Next authorized action** is P0-C review. P0-D requires explicit approval. The original project status remains available through `git show 03515bd:status.md`.
