# CIE engineering report · 16 December 2026

## A. Stage summary

**P0-A complete for local review.** The baseline was clean at `03515bd`. All 75 original tests passed before application edits. The expanded suite passed 111 cases. Both original replay CSVs were reproduced byte for byte. All 39 inventoried artifact hashes remain unchanged.

Baseline preservation, explicit profiles, configuration failure handling, historical replay and documentation are complete. No later remediation stage or Phase II work was undertaken. The original commands are unavailable. The reproductions establish compatible interpretations only.

## B. Changes made

### Created

| File | Change | Reason |
|---|---|---|
| `scripts/risk_profiles.py` | Versioned definitions, validation, selection, hashes and exclusive export writer | One runtime contract for CLI and Flask |
| `tests/test_profiles.py` | 35 regression cases | Exercise real and synthetic boundaries, archives, errors and agreement |
| `tests/test_dashboard_profiles.py` | Local Chromium test | Verify actual rendering and navigation |
| `docs/baseline-03515bd.json` | Pre-edit inventory and environment | Detect changes to historical evidence |
| `docs/replay-interpretations.json` | Original and reproduction hashes plus effective settings | Record how each archive can be matched |
| `CHANGELOG.md` | Dated milestone | Track behavior changes and limitations |
| `DECISIONS.md` | Four decisions | Preserve trade-offs and reversal conditions |
| `docs/architecture.md` | Runtime and batch data flow | Locate responsibility boundaries |
| `docs/model_inference.md` | Target, splits and decision settings | Distinguish model and trigger labels |
| `docs/trigger_and_replay.md` | Profile rules, commands and historical comparison | Reproduce both interpretations |
| `docs/flask_api.md` | Routes, fields and errors | Explain client behavior |
| `docs/dashboard.md` | Browser acceptance procedure | Check profile-dependent display |
| `docs/setup_and_deployment.md` | Windows setup and local operation | Run the prepared demo |
| `docs/reproducibility.md` | Inputs, restoration and integrity checks | Bound reproducibility claims |
| `docs/testing.md` | Commands and observed results | Record failures and resolutions |
| `docs/P0-A-report.md` | Stage review | Assess acceptance and remaining risk |

### Modified

| File | Change | Reason |
|---|---|---|
| `.gitignore` | Exclude both generated output directories | Keep local research exports out of Git |
| `ReadMe.md` | Replace outdated demonstration instructions | Document setup, capabilities and boundaries |
| `status.md` | Replace contradictory progress statements with current matrix | Separate verified behavior from pending work |
| `app.py` | Add configuration endpoint and pass profile selection to services | Expose effective settings |
| `data_service.py` | Accept evaluated trigger availability | Avoid treating file presence as health |
| `risk_engine.py` | Evaluate stored scores by profile, cache by input and thresholds | Avoid stale flags and implicit thresholds |
| `scripts/risk_trigger.py` | Use shared selection, full-precision CSV parsing and safe outputs | Preserve historical evidence and boundaries |
| `scripts/replay_risk.py` | Score full panel once, slice afterwards and attach metadata | Preserve pre-window streaks and identify runs |
| `scripts/risk_inference.py` | Reject missing or empty severity mappings | Prevent silent model setting substitution |
| `static/js/dashboard.js` | Render backend settings and pass selected profile across requests | Keep meter and persistence synchronized |
| `static/css/dashboard.css` | Linear meter markers, legend and degraded styling | Support equal HIGH and trigger thresholds |
| `templates/index.html` | Neutral loading state and meter explanation | Avoid false CLEAR and embedded values |
| `tests/test_risk_model.py` | Require all nine relevant files by name | Extend original unit-neutrality scan to the new module |

### Deleted

None. Earlier README and status text remain in Git at the baseline commit.

## C. Technical explanation

The pre-edit trigger CLI used 0.70 / 0.85 / 0.70. Model replay read a local file when present and otherwise used script defaults. Flask could combine stored activation flags with thresholds from a different configuration. The dashboard independently assumed demo settings. Inference also had its own severity levels, single-day candidate rule and classifier cutoff.

[Profile selection](trigger_and_replay.md) now resolves a complete versioned interpretation. Demo reproduces the preserved project file. Legacy reproduces the older script behavior. Invalid settings terminate CLI processing or surface a degraded risk response. Flask recalculates trigger state from stored scores. Neither archived flags nor four-decimal presentation scores drive decisions.

Compatibility changes include the canonical API labels BELOW_HIGH and NO_DATA, nullable activation when unavailable, named CLI settings in place of individual threshold overrides, and new output paths. The standalone CLI reports a legacy compatibility default for external prediction files when no explicit or environment profile is given. Original project inputs select demo. Use explicit names for portable runs. The [decision log](../DECISIONS.md) explains the trade-offs.

## D. Testing and verification

| Test | Result | Evidence |
|---|---|---|
| Pre-edit suite | 75 passed | [Baseline](baseline-03515bd.json) |
| Expanded suite | 111 passed, no skips | [Commands and intermediate failures](testing.md) |
| Configuration and precedence | Passed | Named, file, environment and external selection, malformed and incomplete files, duplicate keys and edited sidecars |
| Boundary and window behavior | Passed | Inclusive cutoffs, immediately lower floats, missing scores, gaps and a one-day slice retaining four observations |
| November 2022 demo | Exact match | 20 rows, 12 active days, original and generated SHA-256 identical |
| October–December 2024 legacy | Exact match | 92 rows, zero active days, original and generated SHA-256 identical |
| Profile differences | Confirmed | Only 13, 20 and 21 October changed activation in that quarter. Demo streaks were 3, 3 and 4 |
| Full CLI and API histories | Passed | All 1,135 rows compared per profile for dates, stored scores, severity and activation |
| Standalone model rescoring | Passed | Both profiles matched stored history on all 1,135 shared dates for four-decimal scores, severity, count, activation and reason |
| Browser | Passed | Chromium slider, first active date, both profiles and degraded view. No external browser requests or JavaScript errors |
| Manual inspection | Completed | Reviewed CLI output and rendered first-active card. The pre-existing schematic can clip a station label at desktop width |
| Preservation | Passed | 39 local artifacts, including model files, historical CSVs, original configuration, metadata and acquisition manifests |

The two [reproduction records](replay-interpretations.json) are separate from the archived files. No unresolved P0-A test failures remain.

## E. Scientific integrity

The original next-day rainfall-stress target, features, model weights and all historical numerical settings are preserved. Runtime selection and presentation changed. Demo has 25 active days across the full historical series and zero on the examined test split. The latter has 171 rows, 11 positive targets and three isolated qualifying scores. The maximum stored probability is 0.18032351. Legacy has no qualifying observations.

The results verify computation and historical consistency. Neither profile is scientifically validated. No fitting, tuning or model comparison was performed. Units, station representativeness, geographic boundaries, connectivity and flood outcomes remain unverified. Original execution provenance is BLOCKED by missing metadata. The Phase I outputs are reproducible here with restored inputs.

## F. Documentation

The created and modified tables in section B list every documentation file and its purpose. The README reflects the local workflow and links to technical references. Status, changelog and decisions cover the implemented milestone and the review boundary. API fields, output names and test instructions were checked against code and local runs. Clean-environment setup remains unverified.

## G. Git and repository state

Branch `main`. HEAD and the local `origin/main` tracking reference both point to `03515bdae98842764012ba810300c23eb3a3c426`. The initial tree was clean. The review tree contains 13 modified and 16 new files listed above, with no staged changes, deletions, commit or push. No dependency changes. No private datasets were added.

## H. Remaining work and risks

Original commands cannot be inferred uniquely from matching outputs. Excluded inputs and Chromium are required for full local acceptance. The JSON and CSV must stay together. A local hash alone cannot prove provenance or redistribution rights. Outstanding issues include negative rainfall, historical conflicts, reservoir chronology, incomplete provenance, geographic uncertainty and distribution shift. These belong to later review stages. The station schematic remains illustrative.

## I. Review checkpoint

All requested P0-A acceptance checks passed in the available environment. No P0-A criterion remains unmet. **P0-B is ready for the owner's review and separate authorization. Work stops here.**
