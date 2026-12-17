# Trigger profiles and historical replay

| Profile | HIGH ≥ | CRITICAL ≥ | Count at ≥ | Required days | Maximum gap |
|---|---:|---:|---:|---:|---:|
| `phase1_demo_v1` | 0.10 | 0.18 | 0.15 | 3 | 1 day |
| `legacy_trigger_v1` | 0.70 | 0.85 | 0.70 | 3 | 1 day |

Both use `p_xgboost`. Lower scores are BELOW_HIGH. Missing scores yield NO_DATA. Each qualifying observation adds one. A lower score, missing score or gap exceeding one calendar day breaks the streak. A qualifying row after a gap starts at one. The CSV loader sorts dates, then the evaluator rejects invalid or duplicate dates. Direct in-memory evaluation requires sorted input. The evaluator processes full history before selecting an inclusive window.

## Selection order

1. Use an explicit CLI `--profile` or `--trigger-config`, or an API/dashboard `?profile=`. Supplying both CLI selectors fails. API requests accept names only.
2. Otherwise use `CIE_TRIGGER_PROFILE` if set. An empty or unknown value fails.
3. Project operations read `Datasets/metadata/trigger_config.json`. Its preserved values select demo. The standalone trigger CLI and file replay helper retain the legacy default for a different predictions path with no explicit or environment choice. The CLI prints the source. Pass a profile explicitly when moving files.

The Python registry defines version 1. A file must supply all five numeric fields shown in the table and `score_column`. Thresholds are in [0, 1], HIGH cannot exceed CRITICAL, and day counts must be positive integers. Named operations require an exact match. No partial merges, duplicate keys or unidentified profiles are accepted. Trigger history sidecars can be reused if their effective settings and model identity agree. A selected invalid source terminates the CLI or degrades Flask. No fallback follows an error.

For compatibility `TriggerConfig()`, `load_trigger_config(None)` and direct in-memory trigger primitives with omitted config retain legacy semantics. Pass `profiles.select().config` for project settings. The old per-threshold, custom score column and inference override CLI flags are retired. Use versioned profiles on both scripts. `model_inference_v1` is a separate [inference contract](model_inference.md).

## Reproduction commands

Run in the activated environment. Use fresh paths on subsequent runs.

```powershell
python scripts/risk_trigger.py --profile phase1_demo_v1
python scripts/risk_trigger.py --profile legacy_trigger_v1 --history-out artifacts/generated/legacy.csv
python scripts/replay_risk.py --start 2022-11-01 --end 2022-11-20 --with-trigger --profile phase1_demo_v1
python scripts/replay_risk.py --start 2024-10-01 --end 2024-12-31 --with-trigger --profile legacy_trigger_v1
```

The first command creates `artifacts/generated/risk_trigger_history.csv`. The model replay commands write `artifacts/replay/generated/risk_replay_START_END_PROFILE.csv`. Use `--output` to change a model replay path. Omitting `--with-trigger` emits inference only. The trigger CLI's `--replay --start YYYY-MM-DD --end YYYY-MM-DD` prints a table without writing files.

Keep each CSV with its appended `.json` sidecar. The trigger CLI also accepts `--config-out`. Metadata records the effective settings, model and metadata hashes, input SHA-256 and output `history_sha256`. The trigger input is the prediction CSV. Model replay hashes the rainfall source and feature-order file and reports four-decimal export precision. External predictions have unverified model origin. The bundle hash identifies the local reference model. Existing files are refused. A failed write may leave an unmatched sidecar. Verify the pair before use.

## Historical interpretation

The [reproduction records](replay-interpretations.json) identify exact matches. Original generation commands remain unknown. The first archive spans only 1–20 November 2022. It has 12 demo active days. The second covers 1 October–31 December 2024 with zero legacy active days.

| Feature date | Stored score | Demo severity | Demo streak | Legacy streak |
|---|---:|---|---:|---:|
| 2024-10-13 | 0.15487061 | HIGH | 3 | 0 |
| 2024-10-20 | 0.15020107 | HIGH | 3 | 0 |
| 2024-10-21 | 0.18032351 | CRITICAL | 4 | 0 |

These are the only activation disagreements in that archive. The legacy severity is BELOW_HIGH on all three. Neither interpretation establishes a flood event.

## Reservoir display during replay

P0-B adds an optional source-clock cutoff for the reservoir panel. See the [API contract](flask_api.md). It has no effect on stored probabilities, daily features, persistence, profile selection or export formatting.

## P0-C independent episode evaluation

**P1 · Supported.** Checked 17 December 2026 on [p0c-expanding-v1](p0c/protocol.json) and the preserved `03515bd` prediction CSV. [Per-fold and pooled episode results](p0c/persistence.csv) come from `scripts/stress_metrics.py`. The classifier decision does not enter the streak. Each named profile consumes the unrounded forecast probability using `process_prediction_history`. No trigger setting was fitted.

- Align the score using the target date t+1. A stress sequence is an uninterrupted run of positive target days. An activation episode is a run of active target days. A missing date breaks runs and a missing score resets the trigger. A missing label separates known stress runs.
- A sequence is detected if any active day overlaps it. Count each sequence once, even when several activations overlap. False active days are active days with known negative labels. An episode is false if all its days have known negative labels. Without a positive overlap, any unknown label makes the episode unresolved.
- Evaluate the whole development score stream before windowing. Day one starts without prior out-of-fold scores. Folds can inherit a streak across a model change. The benchmark uses its entire archived score history before slicing. Durations and overlaps in window reports are clipped to the window. A carried episode is marked separately. Pooled episode counts are recomputed from the continuous series.
- Wait is elapsed days from the first qualifying feature date to activation. The signed offset is the first overlapping activation's original target start minus the stress onset. Negative means earlier. Nominal issue lead is one day minus that offset. These calendar comparisons cannot establish when an observation was published or when anyone could act.

| Stream | Profile | Qualifying days | Longest streak | Active days | Episodes | Detected / missed sequences | False episodes | False active days |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 600 development days | Demo | 74 | 5 | 19 | 12 | 4 / 44 | 8 | 14 |
| 600 development days | Legacy | 0 | 0 | 0 | 0 | 0 / 48 | 0 | 0 |
| 171 historical test days | Demo | 3 | 1 | 0 | 0 | 0 / 8 | 0 | 0 |
| 171 historical test days | Legacy | 0 | 0 | 0 | 0 | 0 / 8 | 0 | 0 |

**P2 · Supported.** All 12 development demo episodes started on the third qualifying day, two elapsed days after the first. Durations range from one to three days. The four matched offsets, in sequence order, are +2, 0, −1 and +3 days. Nominal issue leads are −1, +1, +2 and −2 days. The 30 September–1 October 2023 episode spans a fold boundary. Its 1 October segment alone is a false active day. The continuous episode overlaps a positive day. Summing fold episodes would double-count this run.

**P3 · Supported.** The simulated network outage removes 98 scores. These days stay on the timeline and cannot support a streak. The [station table](p0c/station_sensitivity.csv) records demo counts by scenario. The local `evaluation.json` contains the underlying sequences and episode dates for both profiles. There are no measured flood outcomes, and threshold suitability remains **Unverified**.
