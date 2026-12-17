# Local Phase I preservation

[Baseline 03515bd](baseline-03515bd.json) captures 39 artifact files and 32 source, documentation and dependency files before changes. SHA-256 identifies local bytes as seen on 16 December 2026. These are newly calculated integrity checks. They confer no redistribution permission. Windows checkout line endings can affect byte hashes.

| Local input | Role |
|---|---|
| `Datasets/processed/model_predictions.csv` | Stored probabilities used by Flask and trigger CLI |
| `Datasets/metadata/trigger_config.json` | Default project profile selection |
| `Datasets/processed/rtff_arg_day_records.csv` | Model rescoring and station display |
| `Datasets/processed/canonical_reservoir.csv` | Reservoir display |
| `models/xgboost_model.json` and `models/model_metadata.json` | Local reference bundle and settings |
| `models/feature_columns.json` | Ordered features for model replay |
| `Datasets/processed/risk_trigger_history.csv` and `artifacts/replay/*.csv` | Preserved comparisons |
| `knowledge_base/` | Optional local PDF inventory |

Use the tracked model and replay files from the baseline checkout. Request authorized copies of excluded inputs from the custodian. Restore them at the exact relative paths in the manifest, retaining any existing evidence separately. The complete preservation check also requires the other processed files, metadata, three acquisition manifests and four plots listed there. No authorized public dataset download is established.

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_profiles.py::test_preservation -q
git show 03515bd:status.md
git show 03515bd:scripts/risk_trigger.py
```

The check compares all artifact bytes against the original inventory. The baseline source hashes are historical references because the implementation has changed. Investigate a mismatch before using a restored copy. Do not run training or ingestion over the baseline to repair missing assets. The repository's historical training path can replace model outputs. Only the P0-A export paths have new overwrite protection.

[Replay interpretations](replay-interpretations.json) record this reproduction's model, source, settings and hashes. Use the [two replay commands](trigger_and_replay.md) to generate comparison copies. P0-A covers local reproduction with available assets. Complete restoration, licensing review and clean-environment acceptance belong to P0-D.

## P0-B local inputs

The expanded tests also require the original `Datasets/raw/rtff/arg/` and `Datasets/raw/rtff/reservoir/` directory trees, their `_manifest.csv` files, nested unlisted tiles and the single original historical CSV under `Datasets/raw/rainfall/`. Restore the remaining local raw assets and policy PDFs to match the complete inventory. Follow the [audit command and trace procedure](data_provenance.md).

The P0-B run uses a fresh directory under `Datasets/audits/`. It leaves the 39 original artifact hashes intact. Compare the local `quality.json` with the [review summary](p0b-quality.json) by metrics. Timestamps and the hash of the timestamped historical quality CSV vary across runs.

## P0-C batch checks

Use the same project root, authorized inputs and [prepared environment](setup_and_deployment.md). The three commands are independent. `--output` must name an unused directory. No acquisition or service startup is required.

```powershell
$run = "artifacts/generated/p0c-" + (New-Guid).Guid
.\venv\Scripts\python.exe -W error scripts/measurement_audit.py --output "$run/measurement_audit"
.\venv\Scripts\python.exe -W error scripts/spatial_audit.py --output "$run/spatial_audit"
.\venv\Scripts\python.exe -W error scripts/reassessment.py --output "$run/reassessment"
```

| Command | Required evidence | Result |
|---|---|---|
| Measurement | `Datasets/audits/p0b/arg_days.csv` and `canonical_rainfall.csv` matching [P0-B](p0b-quality.json) | `measurements.json` and local `arithmetic_differences.csv` |
| Spatial | 13 original KML files below `Datasets/raw/flood/`, `Datasets/metadata/stations.csv`, four `Datasets/raw/rtff/arg/_meta/arg_layer_*.json` captures and matched GCC evidence | `spatial.json`, `hotspots.csv` and `geometry_issues.csv` |
| Reassessment | Baseline `rtff_arg_day_records.csv`, `model_predictions.csv`, `model_evaluation.json`, `model_metadata.json` and `xgboost_model.json`. The geographic ranking uses the same station and boundary evidence. | `predictions.csv`, `station_scores.csv`, `evaluation.json`, `protocol.json` and four aggregate CSVs |

If the P0-B run has a different name, pass `--audit Datasets/audits/p0b_review` to the measurement command. It still requires matching input hashes. To reproduce public-source checks, obtain authorized copies of the captures listed in [sources.json](p0c/sources.json) and place the exact bytes in `Datasets/research/p0c/<filename>`. The register provides the actual retrieval URLs and dates. A fresh response can differ, especially for live dashboards. Preserve changed responses separately for review. The scripts do not fetch, execute or silently accept replacements.

A measurement run returns 1 if R1 or R2 is absent or changed, while retaining the local comparison. The spatial command returns 1 for missing essential map or station evidence or an incomplete layer inventory. Review `source_integrity` for the status of every reference, including context-only pages. Geometry exceptions in a complete inventory are reported even on exit 0. Reassessment can compute statistical results with `geography.status` set to `BLOCKED` if geographic evidence is missing. A hash failure on required baseline inputs stops that run. An existing destination or malformed required input is an error. Investigate the message and use a fresh name. An absent final JSON report indicates an incomplete run.

The main local runs are `artifacts/generated/p0c-review/` and `artifacts/generated/p0c-repeat/`. A fresh GUID run and an in-process check in `artifacts/generated/p0c-verified/` matched them. The [measurement](p0c/measurements.json), [spatial](p0c/spatial.json) and [protocol](p0c/protocol.json) records include SHA-256 of the generated tables. These hashes refer to the original output bytes. Git line-ending normalization or a different numerical environment can change byte equality. Compare contents, confusion counts, dates and tolerances before interpreting differences. These local runs do not establish fresh-clone readiness.
