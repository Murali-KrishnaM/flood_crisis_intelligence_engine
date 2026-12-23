# Local verification

## P0-A verification · 16 December 2026

Commands ran from the repository root using the installed virtual environment. No dependencies were added.

| Command using `venv/Scripts/python -m pytest` | Result |
|---|---|
| `tests -q --disable-warnings` before implementation | 75 passed in 1.61 seconds |
| `tests/test_profiles.py -q --tb=no` before fixes | 7 failed, 1 passed. Configuration, degradation and overwrite regressions reproduced |
| `tests/test_risk_trigger.py tests/test_risk_model.py -q` during implementation | 36 passed, 1 failed on a fixed count of eight source files |
| `tests/test_dashboard_profiles.py -q --tb=short` | Chromium acceptance passed |
| `tests/test_profiles.py tests/test_risk_trigger.py -q --tb=short` | 55 passed after the sidecar consistency fix |
| `tests -q --tb=short` | 111 passed |

The original 75 cases cover pipeline (15), historical rainfall CSV (18), risk model (17), trigger (20) and dashboard (5). The source unit check now requires the original files plus the profile module by name and still scans every matching file. A later regression check caught an inconsistent nested classifier threshold in a reused sidecar. The loader now checks the entire recorded effective configuration.

The 35 profile cases include the two full golden CSV comparisons, exact metadata, boundary precision, cross-window persistence, malformed settings, precedence, CLI and API agreement, and artifact hashes. The additional Chromium test starts a temporary loopback Flask server and blocks external browser requests. It exercises the slider, first active date, demo and legacy labels, degraded state, rainfall availability and browser errors.

Standalone CLI runs compared all 1,135 shared feature dates under each profile. Four-decimal scores, trigger severities, streaks, activations and reasons all matched. The two archive windows matched byte for byte. See [recorded hashes](replay-interpretations.json). The [dashboard guide](dashboard.md) gives manual checks.

These integration checks require the restored [local baseline](reproducibility.md) and installed Chromium. No fresh-clone, machine-wide network isolation, scientific validity or deployment certification is implied.

## P0-B verification · 16 December 2026

Commands ran from the repository root with `venv/Scripts/python`. Data sources and measurement limits are documented in the [quality review](data_quality.md).

| Arguments | Observed result |
|---|---|
| `-m pytest tests -q` before P0-B | 111 passed |
| `-m pytest tests/test_data_integrity.py -q --tb=no` before implementation | Six failures reproduced the missing dispositions, unsafe aggregation, clock ordering, version choice and missing analytical view |
| `scripts/data_audit.py --integrity --run-id p0b` | Complete, 19 CSVs and one JSON report |
| `-m pytest tests/test_provenance.py -q --tb=short` | 17 passed, including raw-to-canonical rebuild in a temporary directory |
| `-m pytest tests/test_dashboard.py -q -W error --tb=short` | Five passed after closing streamed static responses |
| `-m pytest tests -q -W error --tb=short` | 173 passed, zero skipped |

The 62 new tests comprise 45 data-integrity cases and 17 provenance cases. The existing Chromium case now exercises the negative-day notice, water-level review, noon conflicts and day-end reset. The original static response test now closes files and asserts content.

Intermediate failures exposed disagreement between time aliases, extra quoting on string readings, incomplete record fingerprints and an incomplete manifest row. Each received a regression test and correction. The first warnings-as-errors run passed 172 cases and exposed unclosed CSS and JavaScript responses in one pre-existing test. No warnings were suppressed to make the final run pass.

Independent checks recomputed all 1,779 input and 19 output file hashes, verified 14,997 decoded record fingerprints, compared all 21,416 historical tuples to their source fields, and checked 8,913 source times with a second parser. Rebuilt raw pointers and measurements match 125,856 original canonical rainfall rows and 8,913 original non-metadata reservoir rows. The browser check used loopback and blocked external requests. No acquisition, training or external verification was run.

## P0-C verification · 16–17 December 2026

All tests ran with the existing `venv` on `main` at `03515bd` plus the local stage changes. Use repository-root PowerShell. The [batch commands](reproducibility.md) require authorized data. They never download missing evidence.

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_chronological.py tests/test_measurement_audit.py tests/test_reassessment.py tests/test_spatial_audit.py tests/test_station_sensitivity.py tests/test_stress_metrics.py tests/test_ward_boundary.py -q -W error --tb=short
.\venv\Scripts\python.exe -m pytest tests -q -W error --tb=short
.\venv\Scripts\python.exe -m pip check
```

| Check | Observed result |
|---|---|
| Baseline suite after P0-B approval | 173 passed in 15.58 s |
| P0-C tests | 54 passed in 6.39 s |
| Full regression | 227 passed in 27.72 s with warnings as errors, zero skipped |
| Existing dashboard and replay integration | Included in the full suite. Chromium used loopback only. Flask status, profiles, cutoffs and both archived replay comparisons passed. |
| Dependency and syntax checks | `pip check` found no broken requirements. `python -m compileall -q scripts tests` succeeded. |
| Ruff 0.17.6 on the 17 new Python files | Check and format verification passed, Python 3.10 target, 105-column formatting |
| Three complete CLI runs | Measurement, spatial and evaluation commands each exited 0. All 13 files matched byte for byte across the three runs. |
| In-process batch rerun | A Python audit hook would have rejected socket address lookups and outbound connections. The three entry points returned 0 and reproduced the same 13 files. |
| Baseline and source integrity | 39 baseline artifact digests and all 20 supplementary captures matched. Raw, processed, metadata, models, archived replay and policy trees matched the preceding stage. |

The new cases cover 17 boundary and projection tests, six spatial workflow cases, four measurement cases, 11 chronological checks, three station sensitivity cases, 11 metric and persistence cases and two end-to-end evaluation checks. Synthetic maps exercise known geometry, wrong projection and open clips. Station tests reject a changed location or missing CRS. Complete-day checks reject repeated or absent slots. Temporal perturbation verifies fit and first-score independence from later rainfall. Failure cases also exercise immutable destinations, changed inputs, missing scores, gaps, one-class metrics and inherited streaks.

Initial test collections failed while the new modules were absent. An export test subsequently reproduced the missing classifier table before review exports were implemented. Early lint checks flagged imports and formatting. The training inspection banner was initially truncated through a closed PowerShell pipeline, causing an output error. Capturing the full `scripts/train_risk_model.py --inspect` run returned 0. The import-time banner was separately removed to avoid reporting training during analysis. No test was skipped or weakened to obtain the final result.

Manual verification included rendering all five GCC maps, inspecting their old/new tables and Gazette pages 1, 183 and 184, checking the ARG loop order and all five reservoir history branches in R2, and reviewing the 86 geometry exceptions. Poppler reported missing display fonts on the gazette cover. The English notification and ward pages were legible and were cross-checked with the published text. Public catalogue access limits and unresolved semantics are recorded in [sources](data_sources.md).

Independent checks rebuilt all seven reference quantiles and the 600 development and 171 historical labels from retained P0-B observations. For each classifier, pairwise positive/negative ranking with half credit for ties reproduced ROC-AUC. Mean precision at each positive score reproduced AP. Mean squared errors reproduced Brier. A separate three-day rolling predicate and run counts reproduced both profiles' pooled episode results. All 220 difference pointers matched the complete-record P0-B diagnostic. A separate ray-crossing implementation matched all 327 hotspot overlays and all four station results. Direct equality of every XY pair confirmed the 753-point repeated sequence independently of its digest. These checks describe the current workstation and files only.

## P0-D verification · 17 December 2026

The reference checkout is `main` at `7335b12` with the proposed P0-D changes. The original preservation target remains `03515bd`. The [offline procedure](offline_acceptance.md) and [restoration instructions](reproducibility.md) describe the required assets, package media and browser cache.

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_assets.py tests/test_clean_restore.py tests/test_setup_verification.py tests/test_offline.py tests/test_regeneration.py -q -W error --tb=short
.\venv\Scripts\python.exe -m pytest tests -q -W error --tb=short
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope dashboard
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope full
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe -m compileall -q scripts tests
```

| Check | Result and evidence |
|---|---|
| Existing suite before P0-D | 227 passed in 25.57 s with warnings as errors. |
| P0-D targeted | 84 passed in 36.45 s. 44 asset cases, 12 clean restoration cases, seven setup checks, ten network and API checks and 11 regeneration cases. |
| Full local regression | 311 passed in 56.63 s, no skips and warnings as errors. |
| Clean full regression | 311 passed in 62.93 s with `core.autocrlf=false`, a separate venv, verified offline media and zero non-loopback Python socket attempts. A second full run with the default Windows Git setting passed 311 in 62.45 s and recorded zero such attempts. |
| Dashboard-only checkout | 16 passed in 4.45 s with four authorized files, no raw or policy directories and a local Chromium headless shell. The full inventory still reported 1,821 missing entries. |
| Independent HTTP check | Fourteen HTTP 200 responses. Root, CSS, JS, nine APIs and both 13 October 2024 replay interpretations. Loopback server closed and zero external socket events. |
| Offline media and dependency checks | 42 wheel digests and 290 headless-shell files verified. No broken requirements. Python compilation passed. Ruff 0.17.6 passed on ten new modules and the modified browser test. The ten new files also passed formatting at 105 columns for Python 3.10. |
| Original snapshot | Detached `03515bd` with all 39 artifact and 32 workstation source hashes confirmed. Its recorded `python -m pytest tests -q --disable-warnings` command passed 75 tests in 2.55 s. Its ordinary run also passed 75. A separate `-W error` run passed 74 and failed the historical static response test. |
| Regeneration | 43 files plus the completion record. Independent runs had 41 identical output digests. The two time-bearing P0-B results matched after timestamp handling. Both replay CSVs, the archived demo history, features, nine P0-C output tables and native-precision XGBoost probabilities matched. |

### Failures investigated

New test modules initially failed collection before their implementations existed. A targeted test reproduced report paths that could create spurious inputs. Those paths now fail before writes. A separate preflight case detected capture-register drift. Additional coverage includes dry runs, missing and corrupt donors, a concurrent destination writer, a changed staged copy, unreadable paths, a junction, unknown files, invalid schemas, dependency and browser drift, explicit profile overrides and repeat-run refusal.

A preliminary smoke helper assumed every API payload was an object. The corrected check handles the reservoir list. A background Flask process launch was blocked by the execution environment. The check was completed with a temporary in-process Werkzeug server and real HTTP requests on an ephemeral loopback port. The historical `test_static_assets` warning came from two unclosed file responses. `7335b12` already contains the fix. No historical test was edited.

The first Git checkout comparison found CRLF in four P0-C CSVs whose approved hashes use LF. After pinning them, a separate checkout with automatic conversion disabled passed 308 cases and failed the full regeneration check. Only `geography.source_registry_sha256` differed in the protocol. Pinning the register's recorded CRLF bytes and validating all five tracked evidence files at preflight resolved the mismatch. The two line-ending regression tests initially failed before this guard was added. The final reruns above use the original expected hashes.

## Phase II-A retrieval and integration · 18 December 2026

Reference system and commands are in [setup](setup_and_deployment.md), [offline acceptance](offline_acceptance.md) and [the search guide](policy_rag.md). The implementation adds 36 tests to the previous 311. Policy acceptance runs a subset of the full suite. Do not add the counts together.

| Check | Observed result |
|---|---|
| Before policy changes | 311 passed in 65.53 s with warnings promoted to errors. |
| Exact published tree | A clean local clone at `b85f47f` used the independent locked environment. A full dry run and restore supplied 1,825 authorized files. Guarded full regression passed 311 in 48.66 s, with zero blocked non-loopback Python socket attempts. `scripts/regenerate.py --run-id phase1_release` verified 43 outputs. All 1,835 inputs still verified and Git status stayed clean. |
| `venv/Scripts/python -m pytest tests/test_policy_search.py tests/test_policy_service.py -q -W error --tb=short` | 36 passed in 3.73 s. Includes extraction fixtures, overlapping chunks, stale sources, input controls, citation integrity, concurrent requests and markup rendering. |
| `venv/Scripts/python -m pytest tests -q -W error --tb=short` | 347 passed in 51.93 s. |
| Guarded policy acceptance | 52 passed locally in 8.79 s and 52 in the separate checkout in 8.95 s. All 4,780 passages resolved, with identical file hashes, ranks and control outcomes. |
| Guarded full regression | 347 passed locally in 54.54 s and 347 in the separate checkout in 52.57 s. Zero blocked non-loopback Python socket attempts across both scopes. All 1,835 original assets verified afterward. |
| Minimum data | A separate checkout restored four private dashboard files. Its 16 dashboard checks passed before and after the candidate was applied. The policy scope refused a missing index. |
| Reader and data recovery | A first build with no installed reader failed without publishing a snapshot. The reviewed external reader rebuilt identical bytes. A repeat build validated the file without duplication. |
| Local UI and API | A temporary loopback server ran the documented POST example. Chromium at 390 and 1,440 pixels checked all three examples, filenames, citation identity, no match, no panel overflow and unchanged replay date, risk score and trigger. No external page requests or errors were recorded. |
| Git line endings | A disposable clone with a separate Git index exported the 36 proposed files with both Windows conversion and LF checkout settings. The manifest digest, query digests, page ranks, controls and evaluation record matched in both exports. |
| Historical baseline and environment | 56 original Git blobs and 32 source records matched. CPython 3.10.10 and 42 reference packages verified. SQLite FTS5 probe, dependency check and compilation passed. |

### Issues reproduced and addressed

The old route inventory expected only GET endpoints. The updated check retains the original nine GET routes and exercises the new POST. Two initial development questions missed their designated pages. Changes to title matching, stop words and searchable word boundaries improved this set. A fixed-line number without an explicit label led to an extra exclusion and a regression test. A malformed request within the size limit initially produced HTTP 500 through JSON recursion. The API now returns 400. An unreadable local snapshot disables search without changing rainfall output.

The initial evaluation command could complete even after a ranking change. The `--check` regression exercises altered ranks and snapshot digests. The independent question set still has two misses. [Query-level results](policy-evaluation.json) retain both. This test record supports local retrieval and traceability only.

## Phase II-B verification · 18–19 December 2026

Start from an authorized [local installation](setup_and_deployment.md). Use the [offline runbook](offline_acceptance.md) to select prerequisites. From PowerShell in the repository root, the following were the final test commands.

```powershell
$python = '.\venv\Scripts\python.exe'
& $python -m pytest -q -W error --tb=short tests/test_policy_answers.py tests/test_policy_answer_eval.py tests/test_policy_claims.py tests/test_policy_ollama.py
& $python -m pytest tests -q -W error --tb=short
& $python -W error scripts/offline_acceptance.py --scope dashboard
& $python -W error scripts/offline_acceptance.py --scope policy
& $python -W error scripts/offline_acceptance.py --scope answers
& $python -W error scripts/offline_acceptance.py --scope full
& $python -S scripts/assets.py verify
```

| Check | Result |
|---|---|
| Approved Phase II-A before changes | 52 guarded policy tests in 9.18 s and 347 guarded full tests in 50.86 s. All 1,835 assets matched. |
| Focused tests | 91 cases in 1.70 s. Covers bounded loopback HTTP, changed model and PDF identities, tampering, selection schema, conflicting sources, abstention, private storage, API behavior and reproducible evaluation. |
| Direct complete regression | 438 passed in 52.70 s with warnings as errors. |
| Guarded dashboard and policy | 16 passed in 7.00 s and 52 in 9.25 s. The independent checkout also passed 16 with only four restored private files before and after adding Phase II-B. |
| Guarded live answers | 143 passed in 10.50 s locally and 143 in 11.01 s in the independent checkout. These are pytest times. The 37 live cases and receipt checks ran first. |
| Guarded full regression | 438 passed in 52.05 s locally and 438 in 56.19 s in the independent checkout. All four guarded scopes recorded zero blocked non-loopback Python socket attempts. |
| Independent restoration | A local clone at `d82e799` used a separately prepared venv with 42 verified packages and local Chromium. The working tree and the clone used identical candidate code, tests and fixtures. Four dashboard inputs and 1,821 additional files restored. Missing snapshot and missing reader checks failed as expected. The separate reader rebuilt an identical snapshot. |
| Model and evidence | Ollama 0.40.23 and 0.40.24 reproduced the same decisions and quote IDs. All 22 quote hashes and normalized page hashes matched after re-extraction from 20 PDF pages. A second reader matched 21 ignoring whitespace and case. The remaining difference was a line-break hyphen confirmed on TN page 72. |
| API and browser | Real loopback HTTP and PowerShell examples passed. All three question examples, the full question, wrapped citations, audit details, mode changes, stale response rejection, refusal of a live request and unchanged replay state passed at 390 and 1,440 pixels. Zero unexpected external page requests or console errors. |
| Preservation | `scripts/regenerate.py --run-id phase2b_final` in the isolated checkout verified 43 outputs. All 1,835 assets still verified. The historical checks matched 56 original Git blobs and 32 source records. |
| Quality | Python compilation, dependency consistency, environment verification, Ruff lint on changed Python and formatting checks on 13 policy and acceptance files passed. |

### Failures and limitations

- The first real model load exceeded a 45-second socket timeout. The request returned no answer. A warm synthetic check selected the correct statement and declined an unrelated question. The client now uses a 120-second chat socket timeout and two seconds for local metadata. A later cold selection and replay passed.
- The first prompt over-abstained and suggested a same-source conflict. Validation rejected the conflict. Revised instructions improved development results. The challenge retained a weak, well-formed selection as a recorded abstention, distinct from a service failure. [Detailed results](claim_verification.md) identify the misses.
- The original runtime check rejected Ollama 0.40.24 after the local update. A comparison showed identical corpus, model digest, outcomes and claim IDs. Both builds now have their own reviewed measurement digest. Unreviewed versions and changed selections fail strict comparison.
- A receipt from the early prompt failed replay after the prompt changed. A matching final-prompt receipt from 0.40.23 replayed under 0.40.24 with no model call. A wrong question failed as required. Technical diagnostics withhold raw questions and output.
- A browser test changed a synthetic PDF with the panel open. The API correctly withheld results, but the badge still showed `READY`. The updated panel showed `RECHECK`, cleared claims and the receipt, and recovered after restoration. A separate model outage left search available. The same test exercised both failure paths without a page reload.
- Synthetic conflict and failure tests validate software behavior. They cannot establish real-world conflict detection, legal authority or independent semantic agreement. The live evaluation is local to the reviewed environment.

## Phase II-C verification · 20–21 December 2026

The [engineering report](Phase-II-C-report.md) describes the candidate based on `129e5ca`. Before work began, the full suite passed 438 tests in 56.81 s and the answer scope passed 143 in 13.52 s. The 37-case II-B live comparison and the 4,780 citation checks matched. The original baseline still verified against 56 Git objects and 32 files.

### Repeat the checks

Use the [offline setup](setup_and_deployment.md), approved files, local reader, browser cache and the two [separately provisioned models](ollama_integration.md). Remove a process-level profile override. Run from the checkout root. Full regression uses fixtures for inference. The live scopes require the indicated models.

```powershell
$python = '.\venv\Scripts\python.exe'
$env:CIE_TRIGGER_PROFILE = $null
& $python -W error -m compileall -q app.py policy_service.py scripts tests
node --check static/js/policy.js
& $python -W error -m pytest -q tests/test_explanation_checks.py tests/test_policy_generation.py tests/test_policy_explain.py tests/test_policy_explanation_eval.py tests/test_policy_model_trial.py tests/test_policy_answer_eval.py
foreach ($scope in 'dashboard','policy','answers','explanations','full') {
    & $python -W error scripts/offline_acceptance.py --scope $scope
    if ($LASTEXITCODE) { throw "Inspect $scope before continuing" }
}
```

The compile and JavaScript syntax checks passed. Ruff passed on changed Python files. The focused command passed 220 tests in 4.68 s. Node and Ruff are optional development tools outside the app lock.

### What is tested

- `test_explanation_checks.py` covers malformed text, invalid proposals and votes, insufficient overlap, roles, direction, qualifying language, negations, unsupported measurements, quantities, rates, ranges and scope.
- `test_policy_generation.py` covers the ordinal contract, bounded prompts, model identity, request order, context exhaustion, proposal validation and reconstruction without inference.
- `test_policy_explain.py` covers all-or-nothing release, multi-source grouping, abstention, conflicts, wrong questions, changed PDFs, corrupted records, failure to publish, concurrency, unavailable Ollama and Flask request boundaries. Chromium checks a delayed response after an edit. Stable CLI output is compared directly with its replay.
- `test_policy_explanation_eval.py` covers measurement and control gates, disjoint targets, synthetic reviews, exact runtime records and unknown variations. `test_policy_model_trial.py` covers scoring and reviewed model settings. II-B retains its own answer comparison.
- A separate live browser check used 390 × 844 and 1,440 × 940 viewports with only the application's loopback origin allowed. It exercised all three examples, a shared sentence with two open citations, a withheld draft and a live-risk abstention at each width. No page errors, external requests or horizontal overflow occurred. The score, trigger and date stayed unchanged. Each submitted example returned in 2.07–2.37 s in that warm session. Latency is workload dependent.

### Verification findings

The [fixed measurements](explanation-evaluation.json) record 27 designated retrieval hits, 17 explanations and 14 designated citations across 36 targeted requests. The remaining 21 requests stopped before inference. An additional six questions deliberately reached the model with related passages missing an answer. Four abstained at selection and two failed review. The [reproduction procedure](reproducibility.md) exercises those six separately.

The reviewer labelled 17/18 synthetic cases correctly before deterministic checks. It flagged opposing evidence on V17 but also marked the designated text contradictory. All 12 non-supported proposals were blocked. A single engineering reading of the actual explanations found 12 responsive and five partial. Two needed their surrounding scope. These outcomes are separate from page checks and cannot support a broad accuracy claim.

Original-file hashes and exact page and quotation hashes were checked with pypdfium2 5.13.0. A separate pypdf 6.21.4 reading confirmed the text of all 31 located spans. Including fixture targets gave 70 matches across 39 pages. Case, whitespace and discretionary hyphens were normalized only for this second comparison. Visual checks used PDF pages GZ 1, GCC 30, NF 43, NU 78 and TN 66. The two supplemental citations were checked separately.

Development failures included strengthened wording, a copied overlength passage, and an incorrect rejection when two source documents produced the same sentence. Regression tests preceded the corrections. The new target set was reserved until generation settings were fixed. The local service changed from 0.40.24 to 0.40.25. Strict checks initially failed as designed. On copies of the recorded data only the runtime changed relative to a reviewed run. The measurements retain both versions. A separate CLI check initially found a different ordering of model keys. After stable serialization, both the parsed values and displayed JSON matched.

### Final acceptance


The [acceptance guide](offline_acceptance.md) describes the five scopes. Test counts overlap. Times in the table are pytest durations. They exclude restoration, model evaluation, index verification and service startup. Two simultaneous verification processes caused the local service to switch models. This extended the live comparison and did not affect the observed warm browser timings, which were measured separately. Use sequential live commands when reproducing the results.

| Working checkout scope | Passed | Pytest elapsed | Additional checks |
|---|---:|---:|---|
| `dashboard` | 16 | 7.15 s | Six verified assets and local Chromium |
| `policy` | 52 | 9.48 s | All 4,780 citations and both retrieval sets |
| `answers` | 143 | 9.80 s | 37 live cases and the reviewed 0.40.25 digest |
| `explanations` | 358 | 16.77 s | 57 live cases, 18 reviewer probes and verified receipts |
| `full` | 653 | 61.06 s | All 1,835 assets and 215 additional tests since Phase II-B |

All five reported zero blocked non-loopback Python socket attempts. The instrumented process covers the Python client. Chromium was restricted separately. The guard cannot observe all native code, the independent Ollama daemon or machine-wide traffic. The [engineering report](Phase-II-C-report.md) gives the clean setup and source reconstruction evidence.

The independent checkout used the same application and test files with a freshly installed offline environment. It repeated all five scopes. Dashboard passed 16 tests in 7.24 s, policy 52 in 10.20 s, answers 143 in 10.01 s, explanations 358 in 16.12 s and full regression 653 in 74.12 s. All five reported zero blocked attempts. Live decisions and evidence matched the reviewed references. The checkout also reproduced all 43 Phase I outputs from restored assets.

On 21 December, `policy_model_trial.py` repeated all 24 probes for each of the three roles using Ollama 0.40.25. All three synthetic output digests, scores, 4,096-token contexts and resident byte counts matched the [0.40.24 trial](model-comparison.json). The selected model reported 100% GPU placement. The trial sampled 4,641 MiB total GPU use and 3,259 MiB free immediately after the generator run. These values describe that moment on the reference laptop.

## Phase II-D verification · 21–23 December 2026

The original II-C checkout at `1457cd5` passed 653 tests in 62.45 s before this work. The original policy, answers and explanations scopes passed 52, 143 and 358 tests respectively. The [Phase II-D report](Phase-II-D-report.md) lists the changed files and limits. Use the [offline instructions](offline_acceptance.md) to run all seven scopes. Each command uses warnings as errors. Counts overlap. Timings here are pytest durations, excluding comparisons run before pytest.

| Scope | Result in the working checkout | Other observations |
|---|---|---|
| dashboard | 16 passed in 10.26 s | API contracts, profile/browser behavior and network guard. |
| policy | 52 passed in 12.91 s | Original 4,780 citations and earlier reference ranks. |
| quality | 227 passed in 19.86 s | 4,797 citations, four paired retrieval sets and fixed page identities. |
| answers | 143 passed in 13.44 s | Original 37-question live comparison. |
| explanations | 358 passed in 20.34 s | Original 57 live questions and 18 reviewer probes. |
| crosscheck | 533 passed in 28.57 s | 83 live rows including the six related controls, 44 synthetic proposal checks, replay and exact measurement hashes. |
| full | 828 passed in 76.64 s | All test modules and full asset verification. |

Each run reported zero blocked non-loopback Python socket attempts. Browser tests separately checked local requests. The guard cannot prove system-wide isolation. The first measurement took about 675 seconds including live generation, assessment and comparison. It used Ollama 0.40.25, context 4,096, seed 42 and temperature zero. The accepted [reference](policy-quality-evaluation.json) has the same retrieval and return digests as the guarded rerun. No unmeasured trace variant is accepted.

### Added coverage

- `tests/test_policy_supplement.py` has 43 cases for registered crops, row order, OCR changes, sensitive text, versions, pagination, ambiguous and partial-word matches, derived integrity and publication failures.
- `tests/test_policy_discovery.py` has 25 cases for original IDs, variants, unknown concepts, protected terms, limits, page uniqueness, syntax and native filtering before limiting.
- `tests/test_policy_crosscheck.py` has 84 cases for verification order, two roles, malformed votes, independent conflicts, withheld drafts, replay after tampering, receipt failures, private packets, sheet validation, browser behavior and method questions.
- `tests/test_policy_quality_eval.py` has 23 cases for disjoint target pages, controls, raw-vote rescoring, case completeness and reference drift. The existing dashboard and offline tests also exercise the new endpoints and mode switching.

All 175 added tests are included in the full suite. Static checks covered Ruff lint and CPython compilation on 22 changed Python files, Ruff formatting on 19, the Windows PowerShell parser and `node --check static/js/policy.js`.

### Extraction, service and browser exercises

A fresh clone identified 1,825 missing restricted inputs and ten matching tracked files. An isolated CPython 3.10.10 environment installed the 42 wheels with hashes and no index. The dashboard-only restore used four files and passed 16 tests. After full restore, original search passed 52 tests with no supplement. The missing-supplement quality comparison failed as expected. Fresh build and recheck reproduced the registered document, OCR, candidate and index results. A repeated full restore needed zero files. All 1,835 files verified and 43 outputs regenerated.

The OCR review used rendered pages to inspect 31 regions on 17 pages. A third-reading diagnostic found all 25 released quotations in document text flow, versus two in default spatial order. Four withheld quotations differed under text flow. See [the exact procedure](reproducibility.md#optional-third-reader-diagnostic). Agreement is limited to the recorded text.

A loopback Flask exercise used real models and Chromium at 390 × 844 and 1,440 × 940. It checked search results with table formatting, a partial match, return to original search, a pre-inference refusal, a released claim, two citations shown together, a withheld draft and a return to Explain. It compared the current-risk response before and after, replayed the cross-check receipts and checked for overflow, external requests, WebSockets, console errors and stale content. The separate CLI exercise resolved the table citation and replayed an existing rain-garden record, exported a blind packet and compared two simulated sheets. A disagreement flagged item 1 and a duplicated reviewer was rejected. No real independent reviewers were recruited.

### Failures retained in the assessment

| Observation | Resolution and residual risk |
|---|---|
| Whole-page OCR mixed table columns. | Selected cells preserve row order and have pinned region and text hashes. Only reviewed text is searchable. |
| A single opposing ID falsely suggested conflicts on timing or punctuation changes. | Split cross-document comparisons and distinguish different scopes. Contradictions outside retrieved candidates can still be missed. |
| Both reviewers initially accepted a response giving time instead of method on X10. | Added a limited restatement veto. Kept X10 as a known regression and added 12 separate method/reason examples. Five live results were still partly responsive. |
| High-ranked scan headings filled the result window before native filtering. | A failing regression reproduced the lost direct-match label. Filtering now precedes the page limit. |
| The dashboard expected the existing empty-search message. | Restored the message. Kept the assertion and strengthened the live mode-switch check. |
| Strict media verification found an extra 270-byte Chromium log. | The other 292 files matched. A separate verified copy passed. The used cache continues to differ. No manifest or user cache was changed. |

### Repeat on the independent checkout

The separate local clone used the same candidate files and a newly installed hash-locked environment. On 23 December the seven scopes passed again. The respective pytest results were dashboard 16 in 13.66 s, policy 52 in 14.02 s, quality 227 in 21.36 s, answers 143 in 14.42 s, explanations 358 in 20.14 s, crosscheck 533 in 27.00 s and full 828 in 90.00 s. Each scope reported zero blocked non-loopback Python socket attempts. The 790.78 s end-to-end crosscheck run, including live evaluation and pytest, reproduced both recorded hashes.

The [PowerShell API examples](flask_api.md#extended-retrieval-and-cross-check) also passed against a temporary loopback server on an assigned port. The service returned the registered table and a checked explanation. The receipt replayed successfully. The current-risk response stayed identical before and after.
