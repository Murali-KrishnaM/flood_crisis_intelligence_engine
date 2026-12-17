# Crisis Intelligence Engine

CIE is an offline-first research prototype for the Velachery study area in Chennai. It displays historical rainfall, reservoir observations and XGBoost estimates of **next-day high local rainfall stress**. The model has no flood-occurrence target. The display has no official warning status. A separate audit compares the published Ward 177 polygon with the 2018 map. Rainfall representativeness, hydrological connections and physical measurement units remain unverified.

## Run the local demonstration

Use Python 3.10 and PowerShell from the project root. With the existing virtual environment and restored local files, run these commands without network access.

```powershell
.\venv\Scripts\python.exe -m pytest tests -q
.\venv\Scripts\python.exe app.py
```

Open [the dashboard](http://127.0.0.1:5000/) or [the legacy interpretation](http://127.0.0.1:5000/?profile=legacy_trigger_v1). Stop Flask with Ctrl+C. The initial date is the latest stored prediction. Under the original project configuration, **Jump to first recorded trigger** selects 4 November 2022. This is a historical training-period example.

For a new environment, follow [setup and deployment](docs/setup_and_deployment.md). Restore the authorized `Datasets/` tree from the project custodian, including `processed/model_predictions.csv` and `metadata/trigger_config.json`, before running the demonstration. Git excludes these inputs. Confirm hashes using [the baseline instructions](docs/reproducibility.md). A clone alone cannot reproduce the project. The browser test requires Playwright Chromium installed locally.

## What runs

The batch pipeline builds a daily station panel and features with pandas and NumPy. The saved models include logistic regression and XGBoost. Flask reads stored XGBoost scores, evaluates persistence over the full history and serves a local HTML, CSS and JavaScript dashboard. The policy panel inventories local PDFs. The dashboard remains schematic. Live ingestion, geographic overlays in Flask, retrieval, generated explanations and claim verification remain outside this implementation.

The project file currently selects `phase1_demo_v1`. A score of at least 0.15 for three consecutive observed days activates its research trigger. The `legacy_trigger_v1` profile uses 0.70. Neither profile has operational validation. Inference severity and classifier decisions have their own settings.

```powershell
.\venv\Scripts\python.exe scripts/risk_trigger.py --replay --profile phase1_demo_v1 --start 2024-10-13 --end 2024-10-13
```

## P0-B data integrity

The [P0-B review](docs/P0-B-report.md) covers measurement eligibility, conflicting observations, reservoir cutoffs and acquisition lineage. The service applies the new rules to the preserved local files. A negative reading appears as excluded. In the reservoir panel, set 12:00 on 5 December 2023 to inspect conflicting records, then select **Day end**. This control applies to reservoirs only.

The expanded tests require the original RTFF tiles and manifests and historical CSV. With those inputs restored, create a separate local quality report under `Datasets/audits/` using an unused name.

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
