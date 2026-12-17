# CIE project status

**17 December 2026 · Phase I remediation · P0-D awaiting owner review**

P0-A, P0-B and P0-C are approved. P0-D was checked on `main` at `7335b120af90dfb45d7974c3d8f6c619829e6e7e` with the proposed changes. The [P0-D report](docs/P0-D-report.md), [test record](docs/testing.md) and [offline acceptance](docs/offline_acceptance.md) cover 311 passing tests, 1,835 verified files and 43 regenerated outputs. Earlier reviews remain available for [P0-A](docs/P0-A-report.md), [P0-B](docs/P0-B-report.md) and [P0-C](docs/P0-C-report.md).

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
| Flask dashboard and replay | VERIFIED | Both profiles, all nine APIs and a dashboard-only restoration passed on Windows with the local browser. P0-C research results remain separate. |
| Policy PDF inventory | VERIFIED | Five reference files matched their hashes and PDF envelopes. The dashboard also worked with no PDFs. Document authority and completeness remain unverified. |
| Original replay execution history and redistribution rights | BLOCKED | Original replay commands and source licensing grants remain unavailable. |
| Baseline and restoration | VERIFIED | 56 original Git files, 39 original artifacts, 32 historical source hashes and the full local inventory. Both incremental and direct restoration passed. |
| Derived comparisons | VERIFIED | Features, frozen model scores, both replays, demo history and P0-B and P0-C tables matched. Restoration still requires the preserved multi-model prediction archive. |
| Reference offline environment | VERIFIED | Windows x64, Python 3.10.10, hash-locked wheels, isolated venv and Chromium. The candidate passed guarded regression on a local clone. Other platforms and machine-wide traffic isolation are unverified. |
| P0-D review | IN PROGRESS | Implementation, testing and documentation complete. Owner review pending. |
| Phase II | NOT STARTED | Outside remediation scope. |

The model estimates next-day high rainfall stress. The previously examined test contains 171 records, 11 positive labels and eight stress sequences. No test-period tuning, model replacement or trigger change occurred. The schematic dashboard station labels can still clip at some widths. No new component awaits testing. Evidence limits above remain open.

**Next authorized action** is owner review of P0-D. Phase II requires separate authorization. No Phase II work has begun. The original project status is available through `git show 03515bd:status.md`.
