# P0-C engineering review

17 December 2026 · Crisis Intelligence Engine · Phase I remediation · `03515bd` plus local changes

## A. Stage summary

**Implementation, testing and documentation are complete for review.** All ten P0-C work areas were addressed. The measurement dictionary and source investigation record both the evidence found and the remaining blocks. The geographic audit verifies published geometry, historical label differences, coordinate systems, repeated layers and station locations. The statistical audit evaluates changing station inputs, expanding training windows and independent persistence episodes.

| Finding | Assessment and scope |
|---|---|
| 220 of 3,629 comparable daily values differ from their 24-slot arithmetic sum | **Supported** by [M14](measurement_dictionary.md). The source daily field remains authoritative for the existing model policy. |
| The published Ward 177 polygon and 2018 map have 99.94731% intersection over union | **Supported** by [GEO1–3](gis_and_hydrology.md) for the captured versions. Current legal effect remains unresolved. |
| Only one of 26 historical points labelled 177 lies in the service polygon. Seventeen hotspot points of any label lie inside it. | **Supported** by [GEO4–5](gis_and_hydrology.md). Unchanged historical applicability is **Contradicted**. |
| The station named W 178 plots inside 177 | **Supported** by [GEO6](gis_and_hydrology.md) for the archived coordinates and two checked outlines. The naming history is **Unverified**. |
| 600 development forecasts have 79 stress labels. Pooled XGBoost average precision was 0.3235. | **Supported** by [ML1–3](model_training_evaluation.md). These are development results for a rainfall proxy. |
| The demo profile detected 4 of 48 stress sequences and produced 8 false episodes | **Supported** by [P1–3](trigger_and_replay.md). The earlier 171-day test still has zero activations. |

No historical data correction, physical conversion, legal boundary certification, hydrological calculation, operational threshold adoption or production model change was made. Evidence-dependent exclusions are listed in sections E and H. P0-D and Phase II remain outside this stage.

## B. Changes made

Changes are relative to the approved P0-B working tree. The tables list every P0-C project file individually. The 20 supplementary source captures remain under ignored `Datasets/research/p0c/`. Local analytical outputs are described in [reproducibility](reproducibility.md).

### Created files

| File | Change | Reason |
|---|---|---|
| `scripts/research_evidence.py` | Validate registered captures and hash output tables | Detect missing and changed evidence |
| `scripts/measurement_audit.py` | Reconcile exact daily and hourly source records | Test arithmetic consistency without assigning units |
| `scripts/ward_boundary.py` | Validate service polygons and georeferenced map clips | Compare dated and published ward geometry |
| `scripts/kml_audit.py` | Inspect geometries, labels and ordered XY sequences | Preserve invalid records and duplicate lineage |
| `scripts/spatial_audit.py` | Audit station references and assemble spatial outputs | Reconcile coverage and historical assignments |
| `scripts/chronological.py` | Construct embargoed windows and fit temporary classifiers | Keep development separate from the examined test |
| `scripts/stress_metrics.py` | Compute probability metrics and target-aligned episode statistics | Distinguish classification from persistence |
| `scripts/station_sensitivity.py` | Apply fixed subsets, omissions and outages | Compare common dates and changed target definitions separately |
| `scripts/reassessment.py` | Run, reconcile and record the statistical study | Preserve production inputs and archive decisions |
| `scripts/reassessment_tables.py` | Export aggregate review tables | Keep observation-level outputs local |
| `tests/test_measurement_audit.py` | Test complete slot sets, changed inputs and source metadata | Prevent partial or unverified comparisons |
| `tests/test_ward_boundary.py` | Test geometry, viewport, CRS and provenance | Establish known projected answers and safe failure behavior |
| `tests/test_spatial_audit.py` | Test KML, station agreement and exclusive outputs | Cover spatial quality, missing evidence and lineage |
| `tests/test_chronological.py` | Test dates, gaps, future perturbations and missing observations | Protect temporal separation |
| `tests/test_stress_metrics.py` | Test metrics, onset offsets, unknown labels and gaps | Check independent evaluation logic |
| `tests/test_station_sensitivity.py` | Test masks, fixed targets and geographic ordering | Preserve paired comparisons |
| `tests/test_reassessment.py` | Exercise real local inputs and reports | Verify all development windows and stored benchmark |
| [Measurement dictionary](measurement_dictionary.md) | Define field evidence and accepted use | Prevent unsupported unit and chronology claims |
| [GIS and hydrology](gis_and_hydrology.md) | Record geometry, alignment and limitations | Bound geographic conclusions |
| [Feature engineering](feature_engineering.md) | Define the calendar panel and 21 features | Make timing and eligibility explicit |
| [Training and evaluation](model_training_evaluation.md) | Document splits, settings and results | Support independent review |
| [Source register](p0c/sources.json) | Record 20 URLs, hashes, dates and rights status | Trace external evidence |
| [Measurement results](p0c/measurements.json) | Preserve aggregate diagnostics | Link findings to checked inputs |
| [Spatial results](p0c/spatial.json) | Preserve layer, station and map summaries | Reproduce predicates and counts |
| [Protocol](p0c/protocol.json) | Record inputs, parameters, folds and output hashes | Identify the precise evaluation |
| [Classifier table](p0c/classifier.csv) | 138 aggregate rows | Compare folds, seasons and station mixes |
| [Calibration table](p0c/calibration.csv) | 330 probability bands | Show predicted and observed frequencies |
| [Persistence table](p0c/persistence.csv) | 18 profile-window summaries | Review activation and detection separately |
| [Sensitivity table](p0c/station_sensitivity.csv) | Compare 21 scenarios | Quantify coverage and paired performance |
| `docs/P0-C-report.md` | Record this stage review | Identify decisions, verification and the checkpoint |

### Modified files

| File | Change | Reason |
|---|---|---|
| `requirements.txt` | Add bounded Shapely and pyproj requirements | Validate geometry and transform coordinates |
| `scripts/train_risk_model.py` | Restrict the start banner to direct execution | Avoid reporting a training command during helper imports |
| [ReadMe.md](../ReadMe.md) | Describe batch checks and prerequisites | Provide accurate project entry points |
| [status.md](../status.md) | Update verified and blocked features | Record P0-B approval and P0-C review |
| [CHANGELOG.md](../CHANGELOG.md) | Add the P0-C milestone | Preserve release history |
| [DECISIONS.md](../DECISIONS.md) | Record C01–C06 | Explain evidence, modelling and episode choices |
| [Architecture](architecture.md) | Add batch data flows | Explain isolation from Flask |
| [Data sources](data_sources.md) | Add authority, scope and retrieval limitations | Distinguish local inventory and external evidence |
| [Provenance](data_provenance.md) | Document hashes, licences and links | Describe capture and output integrity |
| [Data quality](data_quality.md) | Cross-reference new exceptions | Keep P0-B findings traceable |
| [Rainfall processing](rainfall_processing.md) | Explain stricter diagnostic eligibility | Preserve the source daily rule |
| [Model inference](model_inference.md) | Clarify deployment separation | Distinguish temporary fits from the stored bundle |
| [Trigger and replay](trigger_and_replay.md) | Add independent episode methods and results | Explain timing, carry-over and missing data |
| [Reproducibility](reproducibility.md) | Document local inputs, fresh runs and failures | Enable controlled reruns |
| [Setup](setup_and_deployment.md) | Record installed GIS dependencies and versions | Explain new requirements |
| [Testing](testing.md) | Record executed commands, failures and checks | Provide auditable verification |

### Deleted files

| File | Change | Reason |
|---|---|---|
| None | No project files deleted | Original sources, observations, models and replays preserved |

## C. Technical explanation

The original system had source-labelled measurements, changing station coverage, an examined split and several geographically ambiguous historical layers. The existing inference and persistence code could reproduce the saved results. It could not by itself establish physical meaning, geographic validity or performance across changing conditions.

1. **Measurements.** The first-party dashboard gives field-specific presentation evidence for reservoir values. In the ARG historical view the displayed header sequence differs from the value sequence. The batch check joins P0-B records by exact source pointers, retains incomplete cases outside the comparison and reports differences without altering a measurement.
2. **Geometry.** The new checks require an explicit station CRS, projected service geometry and hash-matched map controls. Each of the 13 KML layers retains an identity and quality report. The service and the 2018 maps agree on all 47 points in the focused version comparison. The old/new tables are only a compatibility screen. An exact repeated point sequence gets one representative and two retained source paths.
3. **Model.** Seven expanding windows use inner validation and two 14-day gaps. Training-only reference quantiles and preprocessing stay within each fold. The 21 station cases hold models and labels fixed. Requiring four stations on the feature date leaves 439 forecasts. On those dates average precision moves from 0.4062 to 0.3980 when lag histories also require complete observations.
4. **Persistence.** The existing trigger processes continuous scores independently of the classification decision. Target-day overlap identifies detected sequences and false episodes. Scores missing in outage simulations break streaks. The three isolated demo qualifiers on the historic test still cannot reach a three-day streak.

The application, API, dashboard, profiles and saved prediction files are unchanged in P0-C. All analysis outputs use new directories. Shapely and pyproj were needed for topology, projected metrics and CRS transformations. The training CLI retains its behavior when launched directly.

## D. Testing and verification

| Test | Result | Evidence |
|---|---|---|
| Starting regression | 173 passed | P0-B working tree, 16 December |
| P0-C targeted tests | 54 passed | Seven new test files, warnings treated as errors |
| Full regression | 227 passed, zero skipped | [Executed commands](testing.md), including Chromium, Flask, two golden exports and baseline hashes |
| Measurement audit | Matched | 5,244 retained days reconciled, 1,615 outside the strict comparison, 220 differences independently traced |
| GIS integration | Matched | 13 layers, 24,475 source placemarks, 86 exceptions, 327 hotspot outputs and four gauges in four station captures. A separate ray-crossing calculation agreed on every point. |
| Manual map and display review | Completed | Gazette, five map tables, ARG order and five reservoir handlers inspected. Source locators and rendering limitations in [testing](testing.md) |
| Development and benchmark | Matched | Independent quantiles, labels, AP, ROC-AUC, Brier and episode counts for 600 development and 171 benchmark rows |
| Repeatability | Identical | Three CLI runs and a fourth in-process check with socket connections blocked. All 13 output files byte-identical. |
| Environment and code checks | Passed | Dependency check, compilation, Ruff lint and formatting on 17 new Python files, direct training inspector |
| Failure paths | Passed after implementation | Missing modules and review table initially failed as expected. Corrected lint findings and reran the inspector after a closed output pipe. No unresolved automated test failure. |
| External verification limits | BLOCKED where evidence is missing | Direct candidate catalogue reads returned HTTP 403. No unverified attribution or licensing claim was adopted. |

See [testing](testing.md) for details and [reproduction](reproducibility.md) for exact inputs. This is local verification on the existing workstation. Clean-environment acceptance was not attempted in this stage.

## E. Scientific integrity

**Preserved.** The target remains next-day high rainfall stress using the available-station mean. No station weighting, raw measurement imputation, extra hydrological predictor, operational conversion or positive-label correction was introduced. The 171 historical targets were used only for archived benchmark reporting. Temporary training and internal classification cutoff estimation took place exclusively on development history. No deployed classifier, severity, candidate or persistence threshold changed.

**Verified within the stated scope.** All 39 original artifact digests and both historical replay interpretations remain reproducible locally. The raw, processed, metadata, model, archived replay and policy trees matched their preceding hashes. The source register, measurement reconciliation, captured ward geometry, ordered duplicate, coordinate concordance and per-fold results can be traced through the section B evidence files.

**Unverified or BLOCKED.** Exact physical units, accumulation basis, availability and timezone, negative-value meaning, reservoir datum and corrections, source licensing, old ward assignment, legal effective dates, current susceptibility, hydrological connectivity and operational performance remain unresolved. No classifier or persistence result measures flood prediction. The high ROC-AUC for January–May is based on only two positives. Performance differences across station scenarios are descriptive. There is no new independent final test.

## F. Documentation

Section B identifies all 13 new and 14 updated documentation and aggregate evidence files. The README covers prerequisites and entry points. The status matrix and changelog record the current review stage. Decisions C01–C06 explain the consequential choices and when to reconsider them. The technical documents describe the commands, output paths, input versions, algorithms, results and unresolved claims. Both prior review reports remain unchanged.

## G. Git and repository state

Branch `main`, HEAD `03515bdae98842764012ba810300c23eb3a3c426`, matching the local `origin/main` tracking reference. Relative to approved P0-B, P0-C creates 30 files and modifies 16. The combined P0-A through P0-C working tree has 24 modified tracked files and 58 untracked files. No staged changes, deletion, commit or push. No raw data, downloaded maps, environment files, restricted observations or per-day evaluation outputs were added to Git.

## H. Remaining work and risks

- Seek dated provider contracts and corrections before changing measurement handling. Live display branches alone are insufficient.
- Establish the KML observation lineage and boundary version. Investigate hotspot placemarks 96, 277 and 278 and the retained W 178 station name before any relabelling.
- Obtain explicit licensing information and authorized restoration copies. Cached HTML can change. New map bytes require a renewed review.
- Future scientific work needs independent outcomes, timestamp availability and a separately authorized selection design. Reservoir routing, terrain, drainage and return-period methods have no validated basis here.
- Fresh-clone restoration, clean-environment checks and final offline acceptance belong to P0-D. Phase II remains outside scope.

## I. Review checkpoint

**P0-C meets the implementation, testing and documentation criteria, including the requirement to mark unavailable evidence BLOCKED.** No software test remains outstanding. The scientific and provenance limitations in sections E and H remain unmet evidence requirements. P0-D is ready for separate authorization after owner review. Work stops here.
