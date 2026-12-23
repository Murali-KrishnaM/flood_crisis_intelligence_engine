# CIE architecture

## Phase I rainfall and replay

```text
RTFF day records -> daily station panel -> features -> saved XGBoost bundle
                                                              |
                                    +-------------------------+------------------+
                                    |                                            |
                         stored model_predictions.csv              replay_risk.py rescoring
                                    |                                            |
                     Flask RiskEngine and risk_trigger.py                   --with-trigger
                                    |                                            |
                                    +-------- full-history persistence ----------+
                                                        |
                                      date selection and presentation
```

Training remains a separate batch job. The model replay CLI reads `rtff_arg_day_records.csv` and the model bundle. Flask reads `model_predictions.csv` and checks model identity and thresholds without running XGBoost. Both consult `scripts/risk_profiles.py`. The archived trigger CSV remains evidence. A missing score resets the count. No date is invented to bridge a gap.

Flask joins historical station and reservoir displays through `DataService`. Those observations do not set the trigger. Reservoir source times are parsed without timezone assumptions. `PolicyService` lists PDFs and independently checks whether local policy search is available. No remote model or document service is required.

See [inference](model_inference.md), [profile selection](trigger_and_replay.md) and [API contracts](flask_api.md).

## P0-B audit and runtime boundary

`scripts/data_audit.py --integrity` reads the two manifests and inventories original files. `source_provenance.py` links files and source IDs. `integrity_audit.py` invokes existing RTFF processors and the historical CSV audit, then writes a new local directory. Source, canonical and analytical tables remain distinct.

`rainfall_quality.py` is shared by the processors, model loader, feature panel and service. `reservoir_quality.py` parses source-clock labels and marks conflicts for the canonical builder and service. The service reads the preserved Phase I files and applies the new rules in memory. It caches transformed inputs by modification time and file size. New audit runs never replace live files or retrain the model.

See [data sources](data_sources.md), [lineage](data_provenance.md), [rainfall processing](rainfall_processing.md) and [quality findings](data_quality.md).

## P0-C offline analysis

The three batch entry points write only to newly created directories. The workstation serves the same Phase I data after an analysis run.

| Entry point | Reads | Responsibilities |
|---|---|---|
| `measurement_audit.py` | Hash-checked P0-B daily and canonical gauge records | Reconcile only complete eligible slot sets. Preserve a separate difference list. |
| `spatial_audit.py` | KML, station catalogue and snapshots, reviewed GCC captures | `ward_boundary.py` validates the service and compares five map outlines. `kml_audit.py` checks topology, layer identity and label overlays. Projected station comparisons are descriptive. |
| `reassessment.py` | Preserved daily station records and model metadata, archived scores after fitting | `chronological.py` fits temporary models, `station_sensitivity.py` masks inputs, `stress_metrics.py` evaluates classification and persistence separately and `reassessment_tables.py` writes review tables. |

`research_evidence.py` checks cached inputs and writes final JSON records with table hashes. The existing trigger, feature, threshold-selection and XGBoost fitting functions are shared. No Flask route consumes these research outputs. The [setup guide](setup_and_deployment.md) identifies the GIS dependencies. No network request is part of these batch commands.

## Offline restoration and comparison

`scripts/assets.py` and `scripts/asset_schema.py` read [reviewed manifests](../manifests/baseline.json) with the standard library. Restoration runs separately from Flask. Policy search reuses the read-only catalog and path checks. The dashboard scope checks the four external and two tracked files needed to serve its core data. The full scope also checks historical raw files, policy PDFs, supplementary evidence and the rest of the archived bundle. `scripts/verify_setup.py` independently checks Git history, installation media and the Python runtime.

`scripts/regenerate.py` reuses the original feature pipeline, frozen XGBoost bundle, replay and trigger commands, integrity audit and P0-C experiments. It compares fresh copies with prior records and writes the input and output digests in a private completion record. Neither the application nor the baseline readers are redirected to those outputs.

`scripts/offline_acceptance.py` verifies the requested scope, installs a process-local network guard before importing Flask, and invokes pytest. Chromium uses a local loopback origin. The [runbook](offline_acceptance.md) describes exactly what is covered. The browser's system-status panel remains an availability indicator. Use the standalone verifier for file integrity.

## Phase II-A retrieval

```text
registered PDFs + reviewed hashes -> isolated reader -> normalized, page-numbered snapshot
                                                          |
                               verify PDFs and pages -> in-memory SQLite FTS5
                                                          |
                              CLI / Flask PolicyService -> ranked excerpts + citation IDs
```

The [policy register](../manifests/policy.json) must agree with the asset catalog. Only an explicit CLI build invokes the external local reader. Flask rechecks source bytes and the private snapshot, serializes access to the in-memory index and withholds results on validation failure. It never accepts uploaded documents or reader paths. The dashboard uses a separate POST endpoint and renders excerpts as text. Query handling has no link to the replay date, score calculation or persistence configuration. See [policy retrieval](policy_rag.md) for page exclusions, indexing, evaluation and the remaining limits.

## Phase II-B answer path

```text
Question -> scope checks -> verified search -> eligible source statements
                                                         |
                                               local Ollama selector
                                                         |
                  repeat search -> check IDs, exact text, offsets and hashes
                                                         |
                  private receipt -> verified read-back -> Flask or CLI result
```

`scripts/policy_answer.py` coordinates retrieval, local inference and release. For this path, `scripts/policy_ollama.py` requests only structured ID selections. `scripts/policy_claims.py` builds candidates and checks attribution against freshly retrieved passages. `scripts/policy_audit.py` stores a digest-addressed record. `scripts/policy_answer_eval.py` reruns case sets and replays their receipts.

The three model modes share a single non-queuing inference slot per application process. No service index lock is held while the model runs. The same question is retrieved again after inference to detect changes before release. Dashboard status makes no model call. Ordinary page search, the stored risk model and replay remain independent. See [Ollama integration](ollama_integration.md) and [evidence checks](claim_verification.md).

## Phase II-C explanation path

```text
question -> II-A search -> II-B eligible spans -> local selection
                                               -> one draft per selected span
                                               -> separate review of each draft
                repeat retrieval -> source and wording checks
                                 -> private record -> release or withhold
```

`scripts/policy_explain.py` coordinates the CLI and Flask route. `scripts/policy_generation.py` constructs the three kinds of local request and reconstructs them during replay. It uses the same loopback transport as the selector with its own pinned model. The client cannot transfer a server URL, model tag, template or source path. Only the server maps ordinals back to evidence.

`scripts/explanation_checks.py` checks draft shape, relevance and preserved facts separately from the model vote. One rejected claim withholds the whole explanation. A possible disagreement exposes source text without selecting a winner. Before returning any successful result the service publishes and checks a versioned local record, including drafts that failed the content checks. See [explanations and limits](policy_explanations.md) for the review boundaries.

`scripts/policy_explanation_eval.py` compares end-to-end behavior with the reviewed measurements. `scripts/policy_model_trial.py` is a separate synthetic comparison tool. Neither runs during dashboard startup. The generator receives no rainfall observations, model probabilities, map layers, trigger state or selected replay date.

## Phase II-D retrieval and cross-check path

```text
registered PDFs + original snapshot + reviewed crops
    -> isolated PDFium, Windows OCR and pypdf build
    -> private supplement with scan text and native quotation offsets
    -> in-memory extended index
          -> extended search including reviewed scans
          -> native candidates only -> original writer and checks
                                    -> separate reviewer and source comparisons
                                    -> all checks and private receipt -> response
```

`PolicyService` owns two in-memory indexes under one reentrant lock. A base change clears both. A supplemental error clears only the extended index. Reload verifies the registered plan, files, source identity and derived content. Query handling does not invoke OCR or run a PDF extractor. The original source locators and all earlier endpoints remain available with their original prerequisites.

`policy_crosscheck.py` shares question validation, the process-wide model slot, post-inference evidence refresh and private publication with Explain. `policy_second_review.py` submits separate assessments and comparisons. `policy_panels.py` exports and compares blind reviews only from a local CLI. No reviewer sheet, generated text or policy score enters rainfall inference, thresholds, reservoir cutoffs or replay. See [the implementation guide](policy_quality.md) and [API contract](flask_api.md).
