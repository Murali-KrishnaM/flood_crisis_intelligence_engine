# Model inference

The stored XGBoost probability `p_xgboost` uses 21 features through feature day t. The target is whether the next day's available-station mean reaches the training-derived threshold of approximately 9.08 source rainfall units. The physical unit remains unverified. The panel covers 1 April 2022 through 10 May 2025. It has 1,136 days and 1,135 labelled predictions. The last feature day in the prediction file is 9 May 2025. Model replay may include 10 May with no observed next-day label.

| Target dates | Rows | Positive targets |
|---|---:|---:|
| Train, 2022-04-02 through 2024-06-03 | 794 | 80 |
| Validation, 2024-06-04 through 2024-11-20 | 170 | 27 |
| Test, 2024-11-21 through 2025-05-10 | 171 | 11 |

`model_inference_v1` preserves three decisions in `models/model_metadata.json`. The classifier cutoff 0.10 was selected using validation F1. Inference severity is LOW below 0.30, MODERATE from 0.30 and HIGH from 0.60. The separate single-day `trigger_candidate` starts at 0.60. None of these fields controls persistence. The matching severity and candidate constants in `scripts/risk_config.py` belong to batch training.

The largest stored probability is 0.18032351. All stored predictions therefore fall below MODERATE and the single-day candidate cutoff. Demo trigger severity can simultaneously be CRITICAL. Only three held-out scores reach 0.15, none consecutively. This is a historical benchmark with very few positives. No model selection, tuning or flood-performance inference was performed.

For replay, `predict_risk_frame` uses the bundle feature order and scores usable days. Missing observations produce NO_DATA. The single-row convenience function returns a rounded score for presentation. Persistence uses the frame or stored CSV probabilities directly. Stored decimal probabilities and native model outputs can differ at finer precision than the four-decimal archive.

## P0-B input consistency

The shared [rainfall policy](rainfall_processing.md) preserves the Phase I exclusion of negative daily values. Input strings, non-finite values, repeated observations and conflicts are checked before aggregation. The daily model loader continues to reject conflicting station-days. No hourly aggregation replaces the daily field. The displayed station counts and means were checked against the model panel, and both golden replay exports remain unchanged.

## P0-C comparison boundary

The [expanding-window study](model_training_evaluation.md) fits temporary development classifiers in memory. It reuses the [21-feature contract](feature_engineering.md) and evaluates both [fixed trigger profiles](trigger_and_replay.md). The research cutoffs are stored with their fold identifiers. No service input, model bundle, score, profile or presentation threshold is replaced. The training start banner is emitted only by the standalone training CLI. Importing the shared fitting helpers performs no training.

## P0-D frozen-model comparison

`scripts/regenerate.py --stage replay` verifies the [ordered inputs and settings](../manifests/profiles.json), reproduces the archived feature CSV, then scores the 1,135 eligible rows with the stored XGBoost model. The maximum absolute difference from the decimal CSV was 6.19 × 10⁻⁹. All scores matched after conversion to the model's native float32 precision. The stored CSV remains the dashboard and full trigger-history input. Its dummy and logistic probability columns are preserved by hash. The logistic Joblib file remains opaque. Run the [comparison workflow](reproducibility.md) in a fresh private directory.
