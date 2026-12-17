# Rainfall features and target timing

Checked 17 December 2026 against `scripts/risk_features.py`, `scripts/chronological.py` and the [P0-C protocol](p0c/protocol.json). All quantities use the [measurement dictionary](measurement_dictionary.md). Rainfall has no verified physical unit.

## One row per calendar day

The observation day is t. Under the retrospective evaluation assumption, the score can use the recorded daily field through t and targets stress on t+1. The collection timezone, daily cutoff, revisions and actual publication time are unknown. The one-day horizon is an alignment rule. Actual advance notice remains unverified.

The daily loader validates source fields and station-day versions, keeps the four configured project stations and uses `source_daily_rainfall_raw`. Finite nonnegative observations contribute. The full calendar preserves gaps. For each day, compute the count of available stations and their equally weighted mean, maximum and minimum. An empty day has count zero and missing rainfall. There is no interpolation, station substitution, weighted spatial surface or hourly reconstruction.

| Group | Count | Construction at t |
|---|---:|---|
| Current and lagged means | 5 | t, t−1, t−2, t−3 and t−7 calendar days |
| Rolling sums | 3 | Windows of 3, 7 and 14 days ending at t. Require at least 2, 5 and 9 observed days respectively. Sum the available observations only. |
| Rainy days | 2 | Count observed means ≥2.5 in the 7 and 14 day windows with the same availability requirements. The cutoff is an inherited research setting. |
| Changes | 2 | Current mean minus the mean one or three days earlier |
| Range and station count | 3 | Maximum, minimum and count on t |
| Missingness and coverage | 2 | Missing daily value indicator and observed daily means in the last seven days divided by seven, including the initial partial window |
| Calendar | 4 | Sine and cosine of month, October–December indicator, June–September indicator, all on t |

**FE1 · Supported.** There are 21 ordered columns, recorded in `protocol.features`. `build_daily_panel` and `build_features` are reused for every scenario. The feature index is shifted forward by one day only to align with target dates. Synthetic date perturbation tests verify the first prediction remains unchanged when its outcome and subsequent observations are replaced.

## Target and missingness

The stress quantity is the next day's mean over available stations. A positive label means that mean reaches the fitted 90th percentile. The reference period includes all observed daily means through the last fit target, including the first observation day. P0-C fits this reference separately for each expanding window. The original classifier had a single cutoff near 9.08. Its stored decisions are unchanged.

Fit and internal validation require a usable current feature day and observed target. During evaluation a missing feature-day mean yields no score. A missing target remains unlabelled even if a score could be issued. Such rows remain in the calendar and are accounted for separately. The original benchmark contains only observed pairs.

**FE2 · Supported for the evaluated panel.** Recomputing daily means from retained P0-B days reproduced all 600 development and 171 benchmark feature-day means, next-day quantities and binary labels. The [evaluation protocol](model_training_evaluation.md) distinguishes the retrospective proxy, the classifier decision and persistence. Geographic coverage, acquisition latency and any link to actual flooding remain **Unverified**.
