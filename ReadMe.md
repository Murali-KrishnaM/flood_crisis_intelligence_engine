# Crisis Intelligence Engine

CIE is an offline-first research prototype for the Velachery study area in Chennai. It displays historical rainfall, reservoir observations and XGBoost estimates of **next-day high local rainfall stress**. The model has no flood-occurrence target. The display has no official warning status. A separate audit compares the published Ward 177 polygon with the 2018 map. Rainfall representativeness, hydrological connections and physical measurement units remain unverified.

## Start from a fresh checkout

The pinned offline setup uses Windows x64 and Python 3.10.10. Git supplies the recorded model bundle, plots and two replay archives. A custodian must supply authorized copies of excluded files. From the repository root, check a new checkout before installing packages.

```powershell
py -3.10 -S scripts/verify_setup.py baseline
py -3.10 -S scripts/assets.py verify --scope dashboard
```

The second command reports four missing inputs on a fresh clone. Follow the [restoration guide](docs/reproducibility.md) for the `--source` and `--dry-run` commands. Use [setup and deployment](docs/setup_and_deployment.md) to install the 42 locked packages and configure Playwright with a local Chromium cache. The dashboard needs the archived predictions, gauge records, canonical reservoir records and project trigger configuration. Full research acceptance uses all 1,835 assets, including five local policy PDFs. The [offline acceptance procedure](docs/offline_acceptance.md) covers the dashboard, original search, local answers, explanations, extended retrieval, cross-checks and full regression.

## Run the local demonstration

Use Python 3.10 and PowerShell from the project root. With the existing virtual environment and restored local files, run these commands without network access.

```powershell
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope dashboard
if ($LASTEXITCODE) { throw 'Review the offline checks first' }
.\venv\Scripts\python.exe app.py
```

Open [the dashboard](http://127.0.0.1:5000/) or [the legacy interpretation](http://127.0.0.1:5000/?profile=legacy_trigger_v1). Stop Flask with Ctrl+C. The initial date is the latest stored prediction. Under the original project configuration, **Jump to first recorded trigger** selects 4 November 2022. This is a historical training-period example.

For the complete regression, restore the full scope and run `.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope full`. To regenerate comparison files, run `.\venv\Scripts\python.exe -W error scripts/regenerate.py --run-id first_review` with a fresh name. Outputs stay in `artifacts/generated/`. See [P0-D results and limitations](docs/P0-D-report.md).

## Search local policy documents

In **Policy evidence**, select **Search pages**. If the optional Phase II-D supplement is ready, clear **Include related wording and reviewed scans** to reproduce the original search. With a prepared index, try **Rain gardens** and open **Citation details** to locate the passage in its source PDF. The [search guide](docs/policy_rag.md) covers the five authorized files, separate build-only PDF reader and verification. From the project root, check a prepared snapshot with these commands.

```powershell
.\venv\Scripts\python.exe scripts/policy_index.py status
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope policy
```

The reference build indexed 997 of 1,366 pages. Search shows local excerpts and may miss relevant pages. It cannot establish policy currency or verify a claim. The original dashboard remains usable without PDFs or a snapshot. See the [Phase II-A review](docs/Phase-II-A-report.md) and [retrieval results](docs/policy-evaluation.json).

## Ask a policy question

**Phase II-B** adds an optional local answer mode. After restoring the policy collection and building the index, use the [Ollama setup and example](docs/ollama_integration.md) to verify the separately provisioned `dolphin3:8b` model. No model download or Python package change is part of application startup.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_answer.py status
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope answers
```

With the dashboard running, choose **Policy evidence → Ask locally**, select a sample question and press **Ask**. Ollama selects source statements and CIE checks their exact wording and location. Expand **Citation details** and **Verification record** to inspect or replay an answer. Search remains available without Ollama.

Across 24 questions with designated answers, 17 results contained a designated fact. All 13 controls returned no answer. Source attribution alone cannot guarantee relevance, current authority or safety. See the [review report](docs/Phase-II-B-report.md), [measurement record](docs/answer-evaluation.json) and [claim checks](docs/claim_verification.md).

## Explain a passage locally

**Phase II-C** adds **Policy evidence → Explain**. Each generated sentence appears with its original source text, an automated assessment and a private verification record. An unsupported draft is withheld. Possible conflicts show the source passages. These summaries describe the archive and cannot establish present conditions, legal authority or emergency advice.

The reviewed generator is `qwen3.5:4b-q4_K_M`. It ran fully on the RTX 5060 Laptop GPU at a 4,096-token context. Ollama reported 2.92 GiB of model residency. See [provisioning and measurements](docs/ollama_integration.md#phase-ii-c-generator) for the exact digest and comparison. With that model and the verified index available, run the following commands.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_explain.py status
.\venv\Scripts\python.exe -W error scripts/policy_explain.py ask "How do rain gardens capture runoff from impervious areas?"
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope explanations
```

In the 57-question evaluation, 17 of 36 targeted questions received explanations. Fourteen cited a designated source span. All 21 controls stopped before model inference. A separate reviewer test blocked all 12 unsupported proposals. Answer quality and source attribution are measured separately. Review the [walkthrough](docs/policy_explanations.md), [case findings](docs/explanation-evaluation.json) and [Phase II-C report](docs/Phase-II-C-report.md). Avoid personal information. Private records can retain generated text even when a draft fails a check.

## Find more pages and cross-check an answer

**Phase II-D** adds selected OCR from 17 reviewed pages and broader wording matches. The extended search covers 1,014 of 1,366 pages. The separate **Cross-check** action uses native PDF text only. A second reader checks each released quotation and `qwen3:8b` assesses the draft without seeing the writer's vote. Both models belong to the Qwen family. They can agree on incomplete wording. Document currency and independent expert validation remain open.

Follow the [build and review guide](docs/policy_quality.md) to prepare the supplement. It requires the original files, the separate PDF reader with pypdf and Pillow, and Windows English OCR at build time. For a prepared system, run the following commands.

```powershell
.\venv\Scripts\python.exe -W error scripts/policy_quality.py status --models
.\venv\Scripts\python.exe -W error scripts/policy_quality.py search "Tamil Nadu revenue divisions taluks villages"
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope quality
.\venv\Scripts\python.exe -W error scripts/offline_acceptance.py --scope crosscheck
```

Try **Policy evidence → Cross-check** with the rain gardens question above. Read the full source under the proposed answer. On the 12 additional questions, the designated page appeared in the first five results for 10 questions, up from three with original search. Across 48 targets, 24 received explanations, 21 with a designated citation. All 35 negative rows abstained. These are local regression results. See the [case findings](docs/policy-quality-evaluation.json) and [Phase II-D report](docs/Phase-II-D-report.md).

## What runs

The batch pipeline builds a daily station panel and features with pandas and NumPy. The saved models include logistic regression and XGBoost. Flask reads stored XGBoost scores, evaluates persistence over the full history and serves a local HTML, CSS and JavaScript dashboard. The policy panel inventories local PDFs and can search a verified private snapshot with SQLite FTS5. The answer, explanation and cross-check paths use local Ollama models and store separate private verification records. The dashboard remains schematic. Live ingestion, geographic overlays in Flask, open-ended model advice, legal applicability checks and operational alerts remain outside this implementation.

The project file currently selects `phase1_demo_v1`. A score of at least 0.15 for three consecutive observed days activates its research trigger. The `legacy_trigger_v1` profile uses 0.70. Neither profile has operational validation. Inference severity and classifier decisions have their own settings.

```powershell
.\venv\Scripts\python.exe scripts/risk_trigger.py --replay --profile phase1_demo_v1 --start 2024-10-13 --end 2024-10-13
```

## P0-B data integrity

The [P0-B review](docs/P0-B-report.md) covers measurement eligibility, conflicting observations, reservoir cutoffs and acquisition lineage. The service applies the new rules to the preserved local files. A negative reading appears as excluded. In the reservoir panel, set 12:00 on 5 December 2023 to inspect conflicting records, then select **Day end**. This control applies to reservoirs only.

The expanded tests require the original RTFF tiles and manifests and historical CSV. With the full authorized inventory restored, create a separate local quality report under `Datasets/audits/` using an unused name.

```powershell
.\venv\Scripts\python.exe scripts/data_audit.py --integrity --run-id p0b_review
```

See [data sources](docs/data_sources.md), [provenance and run IDs](docs/data_provenance.md), [rainfall processing](docs/rainfall_processing.md) and [verified quality findings](docs/data_quality.md). The earlier audit writers refuse to replace existing files.

## P0-C measurement, geography and model evaluation

The [P0-C report](docs/P0-C-report.md) covers three offline research commands. Install the [GIS requirements](docs/setup_and_deployment.md) in the existing environment before disconnecting. Use the [input list and commands](docs/reproducibility.md) to reproduce the analysis in fresh directories. No command replaces the deployed model or reads an external service at runtime.

- The [measurement dictionary](docs/measurement_dictionary.md) evaluates source labels and compares complete gauge records.
- The [GIS audit](docs/gis_and_hydrology.md) checks five published maps, historical labels, station locations, all 13 local KML layers and a repeated 753-point sequence.
- The [feature contract](docs/feature_engineering.md) and [evaluation](docs/model_training_evaluation.md) cover seven expanding windows, 21 station scenarios and separate persistence results. The examined 171-day test remains a historical benchmark.

## Engineering references

- [Current status](status.md), [P0-A report](docs/P0-A-report.md), [changelog](CHANGELOG.md) and [decisions](DECISIONS.md)
- [Architecture](docs/architecture.md), [model inference](docs/model_inference.md) and [trigger and replay](docs/trigger_and_replay.md)
- [Flask API](docs/flask_api.md), [dashboard](docs/dashboard.md) and [testing](docs/testing.md)

The earlier demonstration guide and historical status notes remain available in Git at `03515bd`.
