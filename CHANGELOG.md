# Changelog

## 2026-12-23 · Phase II-D · Search coverage and evidence checks

- Phase II-C was approved at `1457cd5`. Added optional extended search, reviewed OCR for 17 pages, a second text extraction, **Cross-check**, local assessment packets and a paired quality benchmark.
- Fixed table reading order using reviewed cells. Native results are filtered before the five-page limit. Search shows omitted terms. Restored the familiar empty-results message and added a check for answers that only repeat a method or reason question.
- Added two POST routes and two offline scopes. The existing original index, Ask and Explain paths, Python lock, installed models, rainfall scores and triggers are preserved. No feature was removed or deprecated.
- All seven scopes passed locally. The full suite ran 828 tests. Extended search found 10/12 new target pages versus 3/12 previously. All 35 negative rows abstained. The combined checks blocked 28/28 negative synthetic proposals and allowed 16/16 expected positives on the final run. See the [measurements](docs/policy-quality-evaluation.json).
- Of 24 released results, five were incomplete and four had scope concerns in one engineering review. One case was in both groups. Independent human validation and current authority remain open. [Review](docs/Phase-II-D-report.md)

## 2026-12-21 · Phase II-C · Structured explanations and claim verification

- Phase II-B was approved at `129e5ca`. Added **Explain** alongside search and exact quotation, `POST /api/policy-explain`, the `policy_explain.py` CLI, separate review requests and private replay. No score or trigger depends on generated wording.
- Selected local `qwen3.5:4b-q4_K_M` after a three-model comparison on an RTX 5060 Laptop GPU. It ran with 2.92 GiB of model residency at a 4,096-token context. Dolphin remains the II-B selector. Qwen3 8B is available for the optional comparison. No runtime package, default rainfall setting or existing route was removed or deprecated.
- Added checks for numeric drift, qualifiers, direction, assigned roles and conflicting evidence. Fixed a rejection of matching wording supported by two distinct passages. Each source now needs its own review. The dashboard groups identical wording and shows both original quotations. CLI replay uses stable key ordering.
- Kept the 0.40.24 model and decision records and measured Ollama 0.40.25 separately. Added regression checks for reviewed runtimes, receipts, malformed output, stale UI responses, private storage and unavailable sources. Application startup never provisions weights.
- All five offline acceptance scopes passed in the working checkout. The full regression ran 653 tests, the live explanation scope ran 358 and the live quotation scope ran 143. All three include overlapping tests.
- The 57-question evaluation released 17 explanations, including 14 with a designated citation. Automated checks blocked all 12 unsupported synthetic proposals. Six additional queries with related passages also released no claims. Two statements needed source context for scope. Current applicability and independent validation remain open. See the [Phase II-C report](docs/Phase-II-C-report.md), [test results](docs/testing.md) and [measurement record](docs/explanation-evaluation.json).

## 2026-12-19 · Phase II-B · Review build

- Published the approved Phase II-A search implementation at `d82e799`. Added **Ask locally** alongside **Search pages**, `POST /api/policy-answer` and CLI commands for status, asking and receipt replay.
- Integrated a pinned local Ollama model over loopback. It selects statement IDs. Verified source text, page offsets and claim hashes supply the displayed answer. Possible conflicts preserve alternatives. Incompatible outputs and unavailable audit storage release no claims.
- Added private digest-addressed receipts, two answer benchmarks and a live `answers` acceptance scope. Strict comparison covers the prompt, model, runtime, question files, individual quote IDs and measured outcomes.
- Fixed a cold-start timeout, rejected ambiguous JSON and same-source conflicts, distinguished weak evidence from outages and made replay diagnostics specific to the stored evidence. Fixed a stale `READY` badge when a document changed during an answer session.
- The original nine GET routes and search POST remain. System health now distinguishes on-demand local inference and quote checks. The package lock, original PDFs, rainfall model, thresholds and replay behavior are unchanged. Nothing was removed or deprecated.
- All 438 regression tests and 143 answer-scope tests passed in two checkouts. The 37 evaluation cases returned 19 answers with 22 checked quotations. Seventeen included a designated fact. All 13 controls abstained. Relevance and applicability have separate limits. See the [Phase II-B report](docs/Phase-II-B-report.md).

## 2026-12-18 · Phase II-A · Local review

- Published completed Phase I work through P0-D to GitHub `main` at `b85f47f` before starting Phase II. The changes below remain local.
- Added a reviewed PDF register, private page extraction, an in-memory SQLite FTS5 index, citation lookup and two retrieval evaluations. The optional build uses a separate existing PDF reader. The application environment and package lock remain unchanged.
- Added `POST /api/policy-search`, coverage and search readiness, local excerpts and citation details. Retained the original inventory and nine GET routes. Renamed the pending retrieval stage to **Policy search**. No data, feature or threshold was removed.
- Preserved a source title that conflicts with its filename, improved joined-word matching and fixed-line contact detection, and rejected changed snapshots and deeply nested JSON. The new policy acceptance scope detects drift in corpus hashes, ranks and controls.
- All 347 regression tests and 52 policy acceptance tests passed in the working checkout and an independent local reconstruction. Every one of the 4,780 citations resolved. The search missed two of ten separate challenge pages. Extraction excluded 369 pages. See [results and limits](docs/Phase-II-A-report.md). Generated answers and claim verification remain pending.

## 2026-12-17 · P0-D · Unreleased

- Added the original Git tree, a 1,835-file asset inventory, structural contracts, configuration profiles, a reference Windows environment and a 42-package hash lock.
- Added offline verification and scoped, non-overwriting restoration from an authorized local source. Missing, changed, unlisted, unsupported and inaccessible files now have recovery guidance before installation.
- Isolated derived comparisons in new private run directories. Matched 1,136 feature rows, 1,135 frozen-model scores at native precision, both historical replays, the demo trigger history, 19 integrity tables and nine P0-C tables.
- Pinned Git checkout line endings for byte-sensitive references and blocked report paths that could create apparent inputs. Strengthened Chromium isolation and added a process-local Python socket guard. No data, runtime dependency, public API, model, threshold or feature was removed or replaced.
- The existing 227 tests expanded to 311 passing tests, including 84 new ones. Clean installation, full restoration and guarded acceptance passed on the Windows reference platform. The original snapshot's stricter static-file warning is documented separately. Access rights, machine-wide offline isolation and scientific limitations remain open. See the [P0-D report](docs/P0-D-report.md).

## 2026-12-17 · P0-C · Unreleased

- Recorded 20 source captures, a field-level measurement dictionary and 220 complete-record arithmetic discrepancies. Historical units, timing and datum remain unresolved.
- Compared five dated GCC map outlines and the official polygon service. Audited all 13 KML layers, preserved 86 exceptions, identified a repeated 753-point sequence and checked the four station locations against archived CRS evidence.
- Added separate expanding-window classification, fixed-model station experiments and episode evaluation. Seven windows produced 600 forecasts. The demo rule detected four of 48 stress sequences with eight false activation episodes.
- Added Shapely and pyproj for geometry and coordinate checks. Limited the training script's start banner to direct execution. Added no service routes or deployed thresholds. No source, model, replay or feature was removed.
- All 227 tests passed, including 54 new checks. Four local batch runs produced identical files. Legal boundary vintage, operational validity, hydrology and redistribution rights remain unresolved. See the [P0-C report](docs/P0-C-report.md).

## 2026-12-16 · P0-B · Unreleased

- Applied a shared nonnegative rainfall rule to gauge diagnostics, service averages, model inputs and historical eligibility. Preserved original readings and exclusion reasons.
- Added source-clock ordering, an inclusive reservoir cutoff, explicit conflict handling and a record-specific Cholavaram review flag. Updated dashboard controls and notices.
- Added an isolated audit with source and file provenance, full decoded-record fingerprints, separate historical analytical rows and lineage. Audit CSV writers now refuse existing destinations.
- Preserved all baseline artifacts. No changes to thresholds, models, dependencies or measurement units. Scientific interpretation of anomalies remains unresolved.
- All 173 tests passed with warnings treated as errors. See the [P0-B report](docs/P0-B-report.md).

## 2026-12-16 · P0-A · Unreleased

- Captured the Phase I baseline, local environment, SHA-256 inventory and historical replay interpretations.
- Added versioned trigger and inference profiles, shared selection and validation, Flask configuration reporting and profile-aware dashboard labels and meter.
- Replaced cached historical trigger flags with full-history evaluation of stored scores. Removed silent configuration recovery, fixed dashboard thresholds and unversioned CLI overrides.
- Changed export destinations to dedicated generated directories with exclusive creation and JSON metadata. Existing CSV layouts and archived files are preserved.
- Ran the baseline suite (75 passed) and expanded suite (111 passed), including Chromium and golden replay checks. See [testing](docs/testing.md).
- No dataset repair, training, threshold tuning, new dependencies or changes to the examined benchmark. Missing original commands, unverified units and restoration constraints remain open.
