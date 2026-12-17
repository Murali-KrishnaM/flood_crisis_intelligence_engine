# CIE engineering report · P0-B · 16 December 2026

## A. Stage summary

**P0-B is complete for owner review.** All 173 tests passed with warnings treated as errors. The isolated audit reconciled 1,678 acquisition entries and identified four additional tiles. It retained all 21,416 historical rainfall rows and produced 19,883 traceable eligible station-dates. The original model inputs, artifacts and replay exports were preserved.

The implementation covers shared rainfall eligibility, source preservation, reservoir chronology and cutoffs, competing observations, source and file lineage, analytical exclusions, local quality reports and regression tests. The investigation establishes what was recorded and how the application handles it. Units, physical interpretation, authoritative corrections, geography, model reassessment and clean restoration remain outside this stage.

## B. Changes made

The comparison below is against the approved, uncommitted P0-A workspace. The Git totals in section G include both stages.

### Created

| File | Change | Reason |
|---|---|---|
| `scripts/rainfall_quality.py` | Shared numeric eligibility, daily versions and historical analysis | Avoid inconsistent masking and accidental conflict selection |
| `scripts/reservoir_quality.py` | Deterministic clock parser, cutoff validation, grouped conflicts and a record-specific review marker | Restore chronology without timezone assumptions |
| `scripts/source_provenance.py` | Source and file inventories, manifest checks and local SHA-256 | Trace each tile and distinguish newly computed evidence |
| `scripts/integrity_audit.py` | Isolated processing and quality report | Preserve existing processed and metadata files |
| `tests/test_data_integrity.py` | 45 observation, model, service and API cases | Cover eligibility, boundaries, uncertainty and replay |
| `tests/test_provenance.py` | 17 inventory, failure, lineage and rebuild cases | Verify local inputs and reconcile canonical outputs |
| `docs/data_sources.md` | Inventory and source roles | Explain scope and geographic limits |
| `docs/data_provenance.md` | Run instructions, join keys, status definitions and hash origin | Support independent audit |
| `docs/rainfall_processing.md` | Source, quality, aggregation and lineage rules | Explain inclusion and exclusion decisions |
| `docs/data_quality.md` | Evidence assessment, reconciliation and anomaly investigation | Distinguish verified findings from unknowns |
| `docs/p0b-quality.json` | Aggregate review-run metrics and output hashes | Provide a shareable summary without source rows |
| `docs/P0-B-report.md` | Stage findings and checkpoint | Support review |

### Modified

| File | Change | Reason |
|---|---|---|
| `app.py` | Accept and validate reservoir cutoffs | Provide explicit client errors |
| `data_service.py` | Apply shared measurement quality, cache by input version, expose source pointers and select by parsed time | Prevent invalid means, stale records and arbitrary latest-row selection |
| `risk_engine.py` | Pass the optional cutoff and effective feature date | Bound reservoir observations by the replay day |
| `scripts/build_canonical_dataset.py` | Separate transformations from writing, validate joins and carry raw labels and dispositions | Rebuild without touching the baseline |
| `scripts/data_audit.py` | Add isolated CLI mode and run IDs | Make the verification workflow repeatable |
| `scripts/pipeline_common.py` | Complete decoded-record SHA-256 and exclusive CSV creation | Detect changed fields and prevent replacement |
| `scripts/rainfall_csv_processor.py` | Add analytical output and disposition counts | Keep the historical audit intact |
| `scripts/risk_data.py` | Read original text, check versions before masking and report quality | Protect the daily model view |
| `scripts/risk_features.py` | Guard direct panel inputs | Prevent negative values entering aggregates through another entry point |
| `scripts/rtff_arg_processor.py` | Preserve raw values, flags, measurement eligibility and eligible-slot diagnostics | Exclude questionable readings without erasing evidence |
| `scripts/rtff_reservoir_processor.py` | Retain raw fields, identify invalid labels and support tile selection | Preserve source chronology and exclude metadata from the observation audit |
| `static/js/dashboard.js` | Show exclusions, conflicts and review notices, handle cutoff changes and late responses | Prevent misleading replay displays |
| `static/css/dashboard.css` | Style clock controls and quality notices | Keep state legible across screen widths |
| `templates/index.html` | Add source-clock selector and day-end reset | Allow intraday inspection without implying a timezone |
| `tests/test_dashboard.py` | Close streamed static responses and check content | Resolve resource warnings without weakening assertions |
| `tests/test_dashboard_profiles.py` | Exercise daily exclusions, anomaly, noon conflicts and day-end reset in Chromium | Validate visible behavior |
| `ReadMe.md` | Add the audit workflow and technical links | Provide a contributor entry point |
| `status.md` | Record approval, tested scope, limits and next checkpoint | Keep project status current |
| `CHANGELOG.md` | Record the P0-B milestone | Track changes and compatibility |
| `DECISIONS.md` | Add B01–B04 | Explain choices, alternatives and reversal criteria |
| `docs/architecture.md` | Document the runtime and audit boundary | Prevent accidental adoption of a new dataset |
| `docs/dashboard.md` | Add manual replay steps | Reproduce visible quality states |
| `docs/flask_api.md` | Describe cutoff semantics and provenance fields | Maintain the API contract |
| `docs/model_inference.md` | Document shared model input rules | Clarify unchanged scientific settings |
| `docs/reproducibility.md` | List raw inputs and expected variability | Explain audit requirements |
| `docs/setup_and_deployment.md` | Add local test prerequisites | Account for full-data rebuilds |
| `docs/testing.md` | Record commands, failures, corrections and acceptance | Preserve verification evidence |
| `docs/trigger_and_replay.md` | Distinguish the reservoir cutoff from trigger settings | Keep P0-A behavior explicit |

### Local generated files

`Datasets/audits/p0b/` contains `quality.json` and the 19 CSVs listed by name and SHA-256 in the [aggregate record](p0b-quality.json). These include source-level, file-level, historical, gauge and reservoir tables. Git ignores the entire local output. An earlier provisional run remains at `Datasets/audits/p0b_check/`. Automatic approval review rejected its recursive cleanup as blocked by policy. A `SUPERSEDED.txt` marker identifies it as preliminary. Use `p0b/` for review.

### Deleted

No project files or historical evidence were deleted.

## C. Technical explanation

The original service averaged a negative daily observation and used the last station record on duplicates. The gauge diagnostic summed negative slots. The model already masked negative daily numbers. All paths now use the shared measurement rule. The raw value and exclusion reason remain available. A negative slot does not invalidate a separately recorded nonnegative daily total. Daily totals are never synthesized.

The reservoir service looked for `time` while the canonical table supplied `observation_time`. Sorting dates and taking the last row could choose an earlier observation or a competing version. The new parser preserves clock labels, groups equal instants and bounds observations by the replay day and optional inclusive source-clock cutoff. An unresolved latest group returns null measurements and all version pointers. One anomalous Cholavaram level is withheld pending review. Its raw value, timestamp and other measurements remain accessible.

The historical audit previously flagged duplicates without a separate analytical table. Matching copies now contribute once with all source indices. Every conflicting version is unavailable to analysis. Source and file inventories distinguish request dates, fetch labels, local byte counts, decoded lengths and new hashes.

Compatibility changes include additive API fields, nulls for withheld observations, stricter rejection of invalid cutoffs, complete record fingerprints for new outputs and fresh destinations for audit writers. The model, stored predictions and trigger settings remain unchanged. See [decisions](../DECISIONS.md).

## D. Testing and verification

| Test | Result | Evidence |
|---|---|---|
| Approved P0-A baseline | 111 passed | `venv/Scripts/python -m pytest tests -q` before P0-B edits |
| Observation and provenance coverage | 62 new tests passed | 45 data-integrity cases and 17 provenance cases |
| Full suite, warnings as errors | 173 passed | `venv/Scripts/python -m pytest tests -q -W error --tb=short` |
| Audit execution | Complete | `venv/Scripts/python scripts/data_audit.py --integrity --run-id p0b` |
| Input/output verification | Matched | 1,779 file hashes, 19 generated CSV hashes and 14,997 source-record fingerprints checked |
| Raw lineage | Matched | Every negative slot traced to source JSON. Every historical four-field tuple and row index matched |
| Canonical rebuild | Exact field matches | 125,856 rainfall rows and 8,913 non-metadata reservoir rows matched original pointers, labels, status and measurements |
| Chronology | Passed | All 8,913 clock labels agreed with independent parsing. No later observation returned in cutoff cases |
| Model and dashboard consistency | Passed | All 2,454 displayed source dates matched model station counts and daily means. Both golden exports still matched |
| Browser and manual checks | Passed | Local Chromium verified flagged values, four noon conflicts, reset and original profile navigation. Inspected the rendered reservoir panel and checked overflow at 390, 1,024 and 1,366 pixel widths |
| Failure cases | Passed after fixes | Missing, malformed, truncated, repeated, size-mismatched and row-mismatched manifests, unsafe aggregation, lost text, changed record content, disagreeing clocks and unclosed test responses |

The [testing record](testing.md) describes intermediate failures. No unresolved test failure or skipped P0-B acceptance case remains.

## E. Scientific integrity

The [evidence assessment](data_quality.md) records source locations and support levels. The original 69 negative hourly readings include seven duplicated slots. There are 62 canonical negative slots and one negative daily value. All remain traceable. The historical count of 1,361 full-row copies includes three rows inside unresolved groups. Subtracting 1,358 copies and 175 conflict rows yields 19,883 eligible keys.

The five active reservoirs have eight disputed instants with 16 records. Five additional rows behind the original 21-row conflict count were metadata. The unusual value on 7 April 2023 exists in the source. Its meaning and any correction remain **BLOCKED**. No timezone, unit, conversion, imputation, hydrological connection or operational threshold was inferred.

Original acquisition hashes, rights and the reason for negative measurements are unverified. The existing target remains next-day rainfall stress. No retraining, reweighting, threshold tuning or test-set selection occurred. Phase I artifacts and both original replay interpretations remain reproducible locally.

## F. Documentation

Section B lists the 18 documentation artifacts created or updated, including this report. The README, status, changelog and decisions match the review workflow. Technical references describe the implemented API, cutoff, source and analytical contracts. The previous stage report remains an unchanged historical record.

## G. Git and repository state

`main` at `03515bdae98842764012ba810300c23eb3a3c426` matches the local `origin/main` tracking reference. P0-A was approved without a commit. Compared with that approved tree, P0-B created 12 project files and modified 28. Across both stages Git shows 22 modified tracked files and 28 untracked files. No staged changes, dependency additions, commits or pushes. The local datasets and generated reports remain excluded.

## H. Remaining work and risks

The 1,678 manifest entries match bytes and decoded row counts. Four unlisted tiles remain individually identified. Agreement does not prove original content or permission to redistribute. Clock labels establish source ordering only. Actual acquisition latency, timezone, measurement semantics, disputed corrections, geographic validity and operational performance remain unresolved. The intraday control affects reservoirs only. The original schematic station-label limitation persists. Fresh-clone acceptance remains a separate stage.

## I. Review checkpoint

**P0-B satisfies the requested implementation and local verification criteria.** No P0-B criterion remains unmet. P0-C is ready for separate authorization after owner review. No P0-C, P0-D or Phase II implementation has started.
