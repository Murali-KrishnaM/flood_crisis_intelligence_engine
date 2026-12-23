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

## D01 · 2026-12-17 · Preserve Git and historical checkout bytes separately

The Windows snapshot contains byte differences from committed source. `manifests/baseline.json` enumerates all 56 original Git blobs. `scripts/verify_setup.py` also verifies the 32 workstation source records, applying the recorded line-ending interpretation. Hashing the current source as an old baseline would invalidate approved edits. A single global line-ending rule would change evidence. `.gitattributes` instead pins the model and replay checkout bytes, P0-C source register, comparison tables and P0-D records individually. Revisit only with reviewed before-and-after hashes and working-copy tests.

## D02 · 2026-12-17 · Restore approved local files with explicit scope

Runtime data and policy permissions remain unresolved. `manifests/assets.csv` and `schemas.json` list the reviewed snapshot and its contracts. `scripts/assets.py` uses an authorized local folder, with full and dashboard scopes. Automatic downloads could return revised evidence, while broad directory synchronization could copy unrelated private material. The chosen preflight checks all needed files, copies missing restricted inputs only and publishes each from a verified private copy. This costs a second read and requires a filesystem supporting local hard links. An interrupted operation may leave a verified subset. Consider other publication mechanisms only if they preserve the same refusal to replace existing files. Any public distribution requires separate rights evidence.

## D03 · 2026-12-17 · Use a platform-specific offline reference environment

Dependency ranges alone permitted installation drift. `requirements-win-py310.lock` and `manifests/environment.json` pin the exact 42 Windows wheels and headless Chromium files. The original compatible ranges remain in `requirements.txt`. Vendoring executables would embed large platform-dependent binaries in Git. The selected approach needs separately provisioned media. A changed Python version, operating system or package revision requires its own reviewed lock and full acceptance run.

## D04 · 2026-12-17 · Rebuild comparisons in a separate directory

Using the original training or acquisition writers to repair a missing result could overwrite the evidence being checked. `scripts/regenerate.py` verifies inputs before and after a run, reconstructs features and frozen-model scores, and reuses existing P0-A through P0-C comparisons. It preserves the stored multi-model prediction file as a required input and leaves the Joblib archive opaque. It compares float32 predictions at native precision and accounts for the timestamped P0-B records. Production model retraining or substituting derived inputs requires a separately authorized study.

## D05 · 2026-12-17 · Bound the offline acceptance claim

The server can work locally while a frontend resource or optional dependency attempts a remote request. `scripts/offline_acceptance.py` records Python socket attempts and runs the tests with local settings. `tests/test_dashboard_profiles.py` restricts browser requests to the loopback test origin. These checks are scoped to the process and browser context. Native traffic and other processes require separate instrumentation for a stronger isolation claim. Repeat acceptance on any new deployment platform.

## II-A01 · 2026-12-18 · Start with a reproducible lexical baseline

Phase I had a file inventory but no way to find a passage. `scripts/policy_search.py` uses Python's existing SQLite FTS5, title and passage matching, BM25 and deterministic page selection. This provides a small, offline retrieval baseline whose citations and errors can be inspected. Vector retrieval and a combined language-model pipeline would introduce model choice, additional dependencies and another source of evaluation error. The current trade-off is sensitivity to paraphrases and missing text. Revisit the design after measuring alternatives against independently labeled pages. Preserve the [current measurements](docs/policy-evaluation.json) and continue to evaluate retrieval separately from answers.

## II-A02 · 2026-12-18 · Keep extracted evidence private and reproducible

A PDF name alone can misidentify a plan and a data file can change after extraction. `manifests/policy.json` ties display identity, pagination and reviewed page digests to the original asset hashes. `scripts/policy_corpus.py` runs a separately provisioned, version-checked reader only during an explicit build. The verified private snapshot retains normalized pages and reasons for exclusions. Flask constructs its index in memory and rechecks file hashes. This avoids shipping text, running a PDF parser on requests or opening a mutable on-disk SQL database. The costs are startup work, repeated reads, a separate reader and incomplete coverage of scans and possible contact material. Revisit after a reviewed source, reader or extraction change, with independent checksums and comparison of search results.

## II-A03 · 2026-12-18 · Separate search from the risk and answer paths

A historical replay date supplies no evidence that a policy was effective on that day. `policy_service.py`, `app.py` and `static/js/policy.js` expose search as an independent local POST with bounded input, no-store responses and inspectable passages. The existing dashboard runs without an index. Automatic policy advice tied to a trigger would mix evidence categories and imply applicability that has not been established. Generation and independent verification stay pending. Reconsider only with explicit claim provenance, date and applicability checks and a separate assessment of grounded answers.

## II-B01 · 2026-12-19 · Use structured quotation selection for local answers

The approved search supplies source spans but leaves the choice of supporting facts to the reader. `scripts/policy_ollama.py` asks the existing `dolphin3:8b` model to select IDs. `scripts/policy_claims.py` and `scripts/policy_answer.py` assemble exact quotations and check attribution against a fresh retrieval. This advances II-A03 without connecting the model to a trigger. Free-form paraphrases would need independent semantic validation. A model-generated statement can introduce a changed number, location or qualification. The chosen method limits that risk at the cost of incomplete explanations, headings and sensitivity to wording. Consider broader synthesis after a separate grounded-answer and applicability study.

## II-B02 · 2026-12-19 · Check the model locally on demand

The installed model differs from the historical project notes. The client uses the local tag and exact digest observed on the review system. A fixed loopback HTTP client avoids extra Python dependencies, cloud endpoints, automatic model acquisition and alias substitution. The dashboard remains usable without the service. Cold starts can be slow and inference is serialized within a process. Another model requires a documented identity change and fresh validation. A runtime update requires a recorded comparison before strict acceptance. Two independently measured runtime digests preserve the 0.40.23 and 0.40.24 results.

## II-B03 · 2026-12-19 · Require a private receipt before releasing a result

Plain question and document logs would duplicate restricted text. `scripts/policy_audit.py` records a question digest, generation, source and selection IDs, model request digest, checks and UTC timestamp. Exclusive links preserve prior receipts. Replaying a saved selection avoids a second inference. A failed audit prevents release. Hashes can still reveal predictable inputs and storage grows with use. A change to storage, retention or authenticity guarantees requires an explicit review of access and evidence preservation.

## II-B04 · 2026-12-19 · Distinguish retrieval, answer selection and relevance

Page recall can remain unchanged when a model selects the wrong fact. `scripts/policy_answer_eval.py` compares designated source spans, leading quotations, control abstentions and complete outcomes. The [record](docs/answer-evaluation.json) separately identifies partial answers and alternate relevant spans. A well-formed selection failing the overlap check is an abstention. Invalid output or missing infrastructure fails acceptance. Preserve these cases as a regression reference. A larger independently judged set is needed before drawing broader quality conclusions.

## II-C01 · 2026-12-20 · Keep search, exact quotation and generated explanation separate

The owner approved II-B and requested structured explanations on the laptop. Replacing quotation selection would break the existing comparison and make it harder to distinguish retrieval from generated prose. The new `/api/policy-explain` route, CLI and dashboard mode reuse verified retrieval and expose the original evidence for each sentence. All three paths keep rainfall data and triggers outside the model context. No policy route writes scores, profile settings or warnings. A separate route costs an extra interface to maintain.

## II-C02 · 2026-12-20 · Select the generator using this device and task

The previous model failed all three no-answer instructions in the writing comparison. It remains an ID selector for II-B. Qwen3 8B achieved the best synthetic review labels. Qwen3.5 4B Q4_K_M passed every writing probe and released more development answers under the same checks. It also needed less GPU memory at 4,096 tokens. Pin its local tag and digest for explanation selection, drafting and review. Reject incompatible installations without automatic downloads or substitution. See [measurements](docs/model-comparison.json). The comparison is small and tied to the tested prompts and hardware. A future generator change requires fresh quality, privacy and memory checks.

## II-C03 · 2026-12-20 · Verify each statement against its designated passage

Long unconstrained answers make it difficult to identify unsupported details. The application selects at most three distinct spans, drafts one sentence for each and reviews proposals in separate requests. An alternative source can flag a conflict but cannot rescue an unsupported statement. Independent rules check quantities, qualifiers, new names, action direction, some role reversals and relevance. A failed check blocks every generated sentence. Identical wording from distinct sources needs every check and citation. The dashboard groups matching text and displays the quotations by default.

A second always-resident model would use more memory and complicate offline deployment. Using one model for both tasks retains correlated errors. Label the judgment automated, leave applicability unverified and preserve the evidence for independent inspection. Conservative checks can withhold valid drafts and cannot certify truth or complete coverage.

## II-C04 · 2026-12-20 · Preserve private evidence for replay

A hash alone cannot reconstruct a generated statement. Use a separate `policy-explanation-v1` store for draft text, including rejected proposals, exact request commitments, model identity, votes, publication decision and evidence locators. No explicit question or raw passage field is retained. A draft can reproduce either. Require successful restricted publication and read-back before a successful response. Record IDs detect changes relative to a known digest. They provide no signer identity, encryption or access control. Operators must protect storage and decide retention. II-B receipts remain readable through their original tool.

## II-C05 · 2026-12-21 · Keep live measurements and historical replay distinct

A new model call can vary even with a fixed seed. On 0.40.24 the same withheld draft received different relevance votes. Keep the two inspected complete measurements and the differing trace hash. A version update to 0.40.25 changed trace commitments because each contains the runtime. Record new commitments after comparing the actual observations with the old ones. Preserve the earlier measurements. Unknown variants fail even when aggregate counts match. The additional six related-passage controls test model abstention separately from the original scope and retrieval controls. Use fresh independent questions for future generalization claims.

## II-D01 · 2026-12-23 · Keep the original index and attach a reviewed supplement

The archive has blank, short, contact and unreadable pages. Replacing the original snapshot would invalidate earlier commitments. Full-page OCR also mixed adjacent table columns in the first trial. Use `scripts/policy_readers.py`, `scripts/policy_ocr.ps1` and [an explicit region plan](manifests/policy-quality.json) to read 31 regions on 17 eligible pages. Verify image and transcription hashes. The supplement is optional and search-only for scans. The separate reader also records unique pypdf matches for native candidate quotations. Revisit the approved selection only after an independent inspection of new source pages, privacy review and a separate versioned comparison. Build portability and coverage are limited.

## II-D02 · 2026-12-23 · Make retrieval changes visible and reversible

An all-terms query misses names, spelling variants and alternate phrasing. `policy_discovery.py` retains direct results first and allows a fixed vocabulary and one visibly missing concept on qualifying queries. The page limit follows each mode's eligibility filter. An additional embedding model and opaque query rewriting were considered. The local lexical approach preserves deterministic page locators and exposes what was relaxed. Its vocabulary is small and incidental matches remain possible. Preserve the separate original search and its fixtures. Compare any replacement on independently collected queries and controls before adoption.

## II-D03 · 2026-12-23 · Give a distinct reviewer a veto

The II-C model both writes and assesses its proposal. Keep the reviewed generator. Use the installed `qwen3:8b` in `policy_second_review.py` for independent requests without the earlier verdict. Two calls to the same model leave more shared failure modes. A remote reviewer would expand the data boundary. Run both roles serially in the existing process slot. The second reviewer adds latency and shares a model family with the first. Require the original checks, an exact second reading and complete agreement for each claim. Require a new pinned comparison before changing identities, context or release logic.

An early single opposing-ID prompt confused differences in timing or punctuation with conflicts. Compare different-source, nonidentical text in pairs and allow different scope. An early synthetic trial accepted the time of an action as its method. Add a narrow restatement check in `policy_crosscheck.py` and retain the failed trial in the report. This can reject a useful short explanation. No archive result is relabeled or exempted.

## II-D04 · 2026-12-23 · Separate machine decisions and human assessment

A model agreement score cannot supply independent domain review. `policy_panels.py` prepares blind cases, including rejected proposals, and compares two independently completed sheets. Keep these local and separate from HTTP, logs and public fixtures. A vote count that automatically changes a decision would hide disagreements and allow unauthenticated users to override checks. The current workflow compares evidence without changing the recorded result. Any future approval mechanism needs a responsible custodian, verified identities, retention decisions and a separately reviewed process.

## II-D05 · 2026-12-23 · Measure retrieval and answer quality separately

A passage can be relevant yet miss a designated span. A sentence can cite that exact span and still omit a condition. Keep both measures, all abstentions, per-case record digests, separate reviewer errors and a single engineering reading in [the II-D record](docs/policy-quality-evaluation.json). Preserve the duplicate control as a declared repeated observation. The strict live comparison detects drift even on a rejected proposal. A new runtime or verified trace variant requires a documented comparison. Use fresh questions and independent domain readers for broader performance claims.
