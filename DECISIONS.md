# Engineering decisions

## A01 · 2026-12-16 · Preserve incompatible historical settings

The runtime file, old script defaults and inference bundle describe different decisions. A single merged threshold would invalidate at least one archive. `scripts/risk_profiles.py` names the demo and legacy configurations separately and checks inference settings against model metadata. The project file selects a complete matching profile. Explicit selections and the environment have documented precedence. External prediction files retain the legacy CLI default with visible attribution. Arbitrary threshold overrides are unavailable in the named CLI workflow. A new interpretation requires a separately reviewed version and independent evidence.

## A02 · 2026-12-16 · Derive persistence before slicing

The old Flask service combined precomputed flags with independently calculated severity. Reading the archived flags or resetting a streak at each requested window can misrepresent another profile. `risk_engine.py` and both CLIs use the same persistence code on unrounded scores. Flask caches by content digest and thresholds. The trade-off is local hashing and a full calculation on first use. A future persisted cache must verify its input, profile and history identity before replacing this design.

## A03 · 2026-12-16 · Keep historical evidence immutable

Old paths risked overwriting the source configuration and exports. `scripts/risk_trigger.py` and `scripts/replay_risk.py` now use new paths, exclusive creation and paired metadata. Embedding metadata columns would break archived CSV comparisons. A separate JSON record preserves the layout but must travel with its CSV. Repeat runs need unused paths. Revisit only with a reviewed versioned artifact store and migration plan.

## A04 · 2026-12-16 · Make unavailable state explicit

The dashboard previously substituted demo values and could display CLEAR during data loss. Flask now returns a degraded payload and no activation decision on failure. A 200 JSON response preserves existing local clients that inspect status in the body. Clients must check that field. `app.py`, `risk_engine.py` and `static/js/dashboard.js` share this contract. A future versioned API could introduce distinct HTTP error codes after client migration.

## B01 · 2026-12-16 · Separate measurements from eligibility

The old gauge diagnostic and service could include negatives while the model excluded them. `scripts/rainfall_quality.py` preserves observed values and reasons alongside nullable analytical inputs. Positive daily source totals remain independent of ambiguous hourly slots. Replacing negatives with zero or rejecting every affected day would change the scientific interpretation. Revisit only with verified measurement semantics.

## B02 · 2026-12-16 · Select reservoir observations by source clock

The original service ignored canonical time labels. `scripts/reservoir_quality.py` and `data_service.py` use parsed wall time, an inclusive date or explicit reservoir cutoff, and an unknown timezone. Midnight-only or lexicographic ordering would lose chronology. At a disputed latest instant, values are withheld and all sources retained. The specific Cholavaram anomaly is flagged separately. This reduces displayed coverage. Revisit with source corrections, timezone evidence or authoritative revision order.

## B03 · 2026-12-16 · Retain competing versions and exact lineage

Choosing a historical station-day by order or averaging its versions would manufacture a result. `scripts/rainfall_csv_processor.py` preserves all audit rows and produces an independent analytical table with complete row lineage. Conflicting keys and nonidentical source text are withheld. New RTFF fingerprints include the full decoded object. This conservative choice may exclude equivalent formatting variants. Any relaxation requires a documented source equivalence rule.

## B04 · 2026-12-16 · Separate local audits and acquisition evidence

Existing audit paths could replace baseline files. `scripts/data_audit.py` and `scripts/integrity_audit.py` create new, named directories. The CSV writers refuse reuse. `scripts/source_provenance.py` preserves acquisition text, checks manifest paths, bytes and row counts, and labels local hashes separately. Matching counts cannot establish original content. This consumes additional disk space and requires a new run ID on repeat. Revisit if a reviewed artifact store provides immutable versions and original checksums.

## C01 · 2026-12-17 · Preserve uncertainty in measurement definitions

A live display can attach units to a different field, interval or unit branch. `docs/measurement_dictionary.md` separates the official display evidence from accepted analytical units. `scripts/measurement_audit.py` measures agreement on comparable records without deriving missing totals. Relabelling archived values from a toggle or replacing totals with slot sums would affect interpretation and, potentially, labels. Keep source units until a dated field contract and corroborating records establish the archive semantics.

## C02 · 2026-12-17 · Compare dated maps and service geometry

The 2015 label and a current service identifier cannot define the same historical polygon by themselves. `scripts/ward_boundary.py` checks the official service CRS, projected geometry and five dated, hash-checked geographic map clips. `scripts/spatial_audit.py` uses the declared ARG point CRS. pyproj supplies the transformations and Shapely supplies topology and spatial predicates. Using degrees for distances or manually tracing screenshots would sacrifice reproducibility. The source-specific reader deliberately requires review of future map versions. Only a dated legal release trail and validated historical boundary can close the remaining time gap.

## C03 · 2026-12-17 · Preserve spatial exceptions and duplicate lineage

`scripts/kml_audit.py` retains each source and ordinal and selects a representative only for equally ordered, fully valid XY point sequences. Treating matching layers as independent observations inflates counts. Unordered proximity matching could collapse distinct locations. No geometry is automatically repaired. The count therefore includes flagged records until a reviewed analysis filters them. Revisit if original feature identifiers or corrected source geometries become available.

## C04 · 2026-12-17 · Protect the examined period

`scripts/chronological.py` starts quarterly evaluation after one year of observations to capture changes in coverage. Each inner validation lasts 90 days and both gaps cover the longest 14-day lookback. A random split, a single global target quantile or reuse of the historical test for selection would contaminate evaluation. Short seasonal samples make the cutoffs unstable. `scripts/reassessment.py` exposes all folds, retains original validation logic and discards temporary estimators. Any new final selection needs a separately reviewed, unexamined evaluation period.

## C05 · 2026-12-17 · Compare sensor availability on matched dates

`scripts/station_sensitivity.py` applies fixed station masks, omissions and deterministic outages to the same fitted development models. It holds the original target fixed, reports independently calculated proxy changes and compares on shared dates. Retraining every variant would mix changes in input availability, training distribution and model parameters. Fixed-model perturbations test sensitivity and cannot identify an optimal network. Revisit with independently validated coverage, outage patterns and a predeclared retraining study.

## C06 · 2026-12-17 · Score persistence as episodes

Classifier decisions and profile activations answer different questions. `scripts/stress_metrics.py` aligns triggers with target days, counts calendar runs and distinguishes false active days from wholly false episodes. Full history precedes slicing so a quarter boundary cannot erase an existing streak. Fold counts can include carried segments. Use the continuous pooled count for overall detection. A different matching tolerance or operational lead-time definition requires independently established issue times and a reviewed event definition.
