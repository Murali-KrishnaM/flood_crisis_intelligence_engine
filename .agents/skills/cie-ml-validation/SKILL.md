---
name: cie-ml-validation
description: "XGBoost, temporal validation, leakage and metrics. Use when building features, training, tuning or evaluating XGBoost or other models, especially on time-dependent data."
---

# XGBoost, temporal validation, leakage and metrics

## Rules
- Define the prediction time and target horizon before building features.
- Split chronologically. Never shuffle across time; leave a gap when label or feature windows overlap.
- Use only information available at prediction time. Rolling and lag features must look backwards.
- Fit imputers, scalers and encoders on the training fold only.
- Tune and early-stop on validation folds. Keep the final test period untouched until the end.
- Consider spatial leakage when nearby locations appear in both train and test.
- Compare with a simple baseline. Choose metrics for the task and class balance (e.g. PR-AUC for rare events, MAE/RMSE for regression) and report per fold.
- Treat unexpectedly high scores as possible leakage and investigate.
- Record seed, data version, features and parameters.

## Done when
- Split dates reported
- Baseline and per-fold metrics reported
- Leakage checks stated
