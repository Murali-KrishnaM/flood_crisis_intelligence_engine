# P0-D engineering report

**17 December 2026 · Reproducibility and offline acceptance · Ready for owner review**

## A. Stage summary

All ten P0-D work areas are implemented and tested for the Windows reference environment. A new checkout can identify missing inputs before project packages are installed. An authorized four-file restoration supports the historical dashboard. Complete restoration and regeneration were verified separately.

The following claims were checked on 17 December 2026 against the `7335b12` candidate and the `03515bd` preservation target. The identifiers refer to the sections of the [acceptance record](p0d-acceptance.json).

| Evidence | Claim | Assessment |
|---|---|---|
| D1 · [Baseline](../manifests/baseline.json) | All 56 Git blobs matched. A detached historical checkout reproduced 39 original artifact and 32 workstation source hashes. | **Supported** |
| D2 · [Inventory](../manifests/assets.csv) | 1,835 files totaling 309,074,227 bytes were verified. 1,825 require authorized local copies. | **Supported** |
| D3 · [Environment](../manifests/environment.json) | A clean CPython 3.10.10 x64 environment installed 42 locked wheels with no package index or pip cache. The verified Chromium shell ran locally. | **Supported** |
| D4 · [Restoration](reproducibility.md) | Preview, four-file, incremental and single-step restoration succeeded. A repeat copied zero. | **Supported** |
| D5 · [Regeneration](../scripts/regenerate.py) | All 43 comparisons were reproduced, with 41 byte-identical files and two timestamp-dependent files. | **Supported** |
| D6 · [Tests](testing.md) | The current 311-test suite passed locally and in two clean environments. The guarded runs saw zero external Python socket attempts or external browser requests. | **Supported** |
| D4 and D6 | A clone of the existing upstream commit supplies all necessary software and data. | **Contradicted**. P0-D remains a local candidate. The excluded inputs require authorization. |
| D6 | The entire machine operated in a physical air gap. | **Unverified**. The evidence covers offline installation and the guarded application and browser paths. |

No data distribution, live collection, production deployment, operational warning validation, model replacement or Phase II work was undertaken.

## B. Changes made

The comparison point is the approved P0-C implementation at `7335b12`. Local installation media, restored test copies and private outputs are excluded from the project file counts. On the review workstation, ignored `artifacts/generated/p0d-local/` holds the verified installation media and local check reports. The final private comparison run is `artifacts/generated/p0d-verified/`. The temporary clone folder went to the Windows Recycle Bin after verification.

### Created files

| File | Change | Reason |
|---|---|---|
| `.gitattributes` | Pin checkout representations for hash-sensitive files | Stabilize both Windows Git settings |
| `manifests/baseline.json` | Record original commit, tree, blob IDs, sizes, hashes and inventory digests | Distinguish historical Git bytes from later development |
| `manifests/assets.csv` | Index eight collections and their access requirements | Enumerate each expected file without shipping it |
| `manifests/schemas.json` | Record 63 structural contracts and the known mixed-width log | Detect schema drift while retaining historical irregularities |
| `manifests/profiles.json` | Freeze trigger and inference settings and 21-feature order | Detect profile drift |
| `manifests/environment.json` | Record runtime, wheel and Chromium evidence | Check offline prerequisites |
| `requirements-win-py310.lock` | Pin 42 packages and their wheel hashes | Prevent dependency drift during offline installation |
| `scripts/asset_schema.py` | Validate paths, formats, tables, predictions and model metadata | Check data contracts without installed packages |
| `scripts/assets.py` | Add scoped verification, diagnostics, preview and exclusive copying | Restore only approved missing files |
| `scripts/verify_setup.py` | Check Git objects, local media and installed runtime | Diagnose missing history, dependency and browser mismatches |
| `scripts/regenerate.py` | Rebuild features, scores, histories, replays and P0-B and P0-C comparisons | Verify derived results without replacing preserved evidence |
| `scripts/offline_acceptance.py` | Verify inputs and run guarded API, browser or full regression tests | Expose unexpected Python network use |
| `tests/test_assets.py` | 44 verification and restoration cases | Cover malformed data, unsafe paths and interrupted publication |
| `tests/test_clean_restore.py` | 12 disposable checkout cases | Exercise the uninstalled CLI and actual catalog |
| `tests/test_setup_verification.py` | Seven setup cases | Detect history, package and browser drift |
| `tests/test_regeneration.py` | 11 reconstruction cases | Exercise comparisons, failure markers and repeat-run refusal |
| `tests/test_offline.py` | Ten socket and API cases | Test both allowed and rejected traffic and all nine APIs |
| `docs/offline_acceptance.md` | Document the clean rehearsal and its network boundary | Make acceptance repeatable |
| `docs/p0d-acceptance.json` | Publish aggregate counts, checksums, validation scope and limits | Supply machine-readable evidence without raw observations |
| `docs/P0-D-report.md` | Record stage scope, verification and review boundary | Support the owner decision |

### Modified files

| File | Change | Reason |
|---|---|---|
| `tests/test_dashboard_profiles.py` | Restrict requests at browser-context level and monitor unexpected sockets | Exercise the actual local dashboard under controlled networking |
| `ReadMe.md` | Add first-checkout, offline and regeneration entry points | Guide contributors to the appropriate scope |
| `status.md` | Record P0-C approval and P0-D verification, limitations and pending review | Keep live status accurate |
| `CHANGELOG.md` | Add the dated P0-D milestone | Record shipped changes and outstanding limits |
| `DECISIONS.md` | Add D01 to D05 | Explain alternatives, impacts and reversal conditions |
| `docs/architecture.md` | Map the offline tooling and its separation from Flask | Clarify runtime data flow |
| `docs/data_provenance.md` | Connect access classes to historical evidence | Keep hash evidence separate from rights and authority |
| `docs/model_inference.md` | Describe fresh scoring at float32 precision | State exactly which model outputs were reproduced |
| `docs/reproducibility.md` | Document all input groups, diagnostics, restoration and regeneration | Provide safe recovery instructions |
| `docs/setup_and_deployment.md` | Add the offline installation guide and media checks | Reproduce the Windows environment |
| `docs/testing.md` | Record command lines, observed results and failures | Distinguish current acceptance from the original historical behavior |

### Deleted files

| File | Change | Reason |
|---|---|---|
| None | No project file deleted | Retain approved work and historical evidence |

## C. Technical explanation

The previous local demonstration depended on ignored directories, package ranges and a previously installed browser. The 39-file archive check was useful once files existed, but a fresh checkout lacked a complete inventory, an offline dependency lock and a way to distinguish recoverable omissions from changed evidence.

The standard-library verifier reconciles the original records with 1,835 catalog entries and the 20 P0-C source captures. It checks lengths and hashes before structural validation. The prediction contract includes a one-day horizon, increasing dates and bounded probabilities. Unknown files, missing sources, access restrictions, redirected paths and invalid structures remain separate findings. The policy check reads hashes and file envelopes only. The archived Joblib model remains opaque.

Restoration checks every existing destination and every required source before copying. The donor may contain unrelated files. Only listed missing restricted files are copied. Each staged file is checked again and published without replacing an existing file. This requires local hard-link support. An interruption may leave a verified subset, so reruns inspect existing data first. Reports cannot occupy missing project inputs.

Regeneration writes solely beneath a fresh private run directory. The workflow verifies its 1,806 required inputs before and after reconstruction. The two older prediction and daily observation files remain authoritative inputs. Reassessment fits temporary development estimators only. A completion record is written after the comparisons pass. No runtime service, public Flask route, configuration precedence or operational decision behavior changed.

## D. Testing and verification

All results below were observed locally. The [detailed commands](testing.md) and [clean-environment steps](offline_acceptance.md) include setup and expected exit statuses.

| Test | Result | Evidence |
|---|---|---|
| Existing suite before P0-D | 227 passed | 25.57 s with warnings as errors |
| P0-D targeted cases | 84 passed | 36.45 s across five new test modules |
| Full project regression | 311 passed | 56.63 s, zero failures or skips |
| Full guarded acceptance in two fresh virtual environments | 311 passed in each | 62.93 s with conversion disabled and 62.45 s with the Windows default. Verified media, no broken dependencies and zero non-loopback Python attempts |
| Dashboard-only clone | 16 passed | Four restricted files plus two tracked files. A full check still reported 1,821 missing. No raw data or policy PDFs present |
| Missing data and manual HTTP checks | Passed | Before restore, configuration, current risk, history and replay were degraded. After restore, 14 HTTP 200 responses, five reservoirs, five PDF entries, correct active and clear states on 13 October 2024 |
| Recovery and failure cases | Passed | Same-length corruption, altered staged bytes, read errors, unsafe report locations, junction, competing writer, unsupported type, schema mismatch and register drift |
| Detached historical checkout | 75 passed under the recorded command | Also 75 with ordinary pytest. The stricter historical run had 74 passes and one failure from unclosed static responses. The current tests already close them |
| Independent regeneration | Passed | 1,136 feature rows and 1,135 scores. Both archived replays, original demo history, 19 P0-B and nine P0-C tables matched. Existing run name refused |
| Dependency and code checks | Passed | `pip check`, compilation, Ruff lint and formatting, Git whitespace checks, documentation links and inventory reconciliation |

**Failures resolved during the stage.** Initial tests preceded their modules. The first smoke helper treated the reservoir list as an object. The corrected check passed. Tests also exposed report placement inside input directories, source-register drift and two checkout dependencies. A clean run with 308 passes and one protocol failure isolated the last issue to the source-register digest. New checkout rules preserve the original LF comparison tables and CRLF source register. No expected hash was relaxed. The environment rejected the separate background Flask launch. The HTTP check ran successfully with an in-process loopback server. The old snapshot's warnings-as-errors failure is preserved as a historical limitation.

## E. Scientific integrity

- **Supported for reproduction.** The target remains next-day high local rainfall stress. Both [trigger profiles](../manifests/profiles.json), inference decisions, feature order and model bytes were preserved. XGBoost outputs matched at float32 precision. The maximum absolute difference from the archived decimal scores was 6.19 × 10⁻⁹. The two replay windows contain 20 and 92 rows.
- **Supported within the original design.** Reproducing the P0-C tables did not select a new model, threshold or network. The 171 examined targets remain a historical benchmark. No test-period tuning occurred. No new audit result was substituted into Flask.
- **Partially supported for historical reconstruction.** The archived software, source records, stored scores and replay interpretations are reproducible with authorized copies on the reference system. Original acquisition conditions, undocumented replay execution choices and a fresh training run were not established. The logistic and dummy score columns are preserved as archived bytes.
- **Unverified and BLOCKED.** Source units and publication times, historical map applicability, representative gauge coverage, hydrological connectivity, operational suitability and redistribution rights require independent evidence. See the [measurement dictionary](measurement_dictionary.md), [geographic review](gis_and_hydrology.md) and [evaluation](model_training_evaluation.md). A matching hash cannot validate those assumptions. There is no flood-occurrence target or official warning authority.

## F. Documentation

Section B lists every changed documentation and evidence file with its purpose. The [README](../ReadMe.md), [live status](../status.md), [changelog](../CHANGELOG.md) and [decision log](../DECISIONS.md) now describe the reviewed candidate. The technical instructions cover dependency installation, data permissions, both restoration scopes, regeneration, API and browser checks, test failures and recovery. The command names, relative paths, result counts and linked files were checked against the implementation. The earlier stage reports remain historical records.

## G. Git and repository state

The working branch is `main` at `7335b120af90dfb45d7974c3d8f6c619829e6e7e`, matching the local `origin/main` tracking reference at review. This P0-C commit became visible during the stage. Its approved files matched the pre-stage snapshot. The preserved historical target is `03515bdae98842764012ba810300c23eb3a3c426`.

The working tree has 11 modified tracked files and 20 new untracked files, with no deletions or staged changes. No P0-D commit or push was made. Scratch clones were local. A separate Git index in a disposable clone applied the candidate checkout rules. Neither a remote P0-D checkout nor a published revision was tested. No datasets, PDFs, credentials, virtual environments, wheel files, browser binaries or individual research rows were added to the proposed Git changes.

## H. Remaining work and risks

Authorized data access and installation media are still prerequisites. The lock covers Windows x64 and CPython 3.10.10. Other systems, machine-wide isolation, a production server and prospective scientific performance remain unverified. Never use the historical training writer to repair the preserved installation. Escalate genuine source changes for review. Owners should repeat the [offline procedure](offline_acceptance.md) on the actual P0-D commit once one exists.

## I. Review checkpoint

**P0-D meets the requested implementation, testing and documentation criteria for the reference environment.** No P0-D software check remains pending. The historical warning and scientific and access limitations above remain explicit. Owner review is the next step. Phase II requires separate authorization and has not started.
