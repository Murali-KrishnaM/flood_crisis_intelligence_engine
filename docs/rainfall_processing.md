# Rainfall processing and eligibility

## Shared rule

`scripts/rainfall_quality.py` separates the observed value, measurement status and eligible value. Only finite, nonnegative measurements contribute. A measured zero is valid. Negative values retain the original reading and the reason `negative_unresolved`. Null, missing and nonnumeric fields cannot contribute. An empty set of eligible readings remains missing.

The RTFF raw processor preserves the source date, slot label and index, original file, record index and daily field. A slot index describes field order only. No verified accumulation interval or timezone is implied. `daily_minus_hourly_sum` is a diagnostic using eligible present readings only. It stays missing for an unusable daily field or no usable slot. The source daily total is never reconstructed from hourly data.

A positive or zero source daily value remains independently usable when individual hourly readings are negative. Its hourly flags stay attached. This preserves the existing daily model policy. The 7 February 2023 NIOT daily value of −0.2 is excluded. No unit or correction is assigned.

## RTFF views

- `arg_hours.csv` and `arg_days.csv` preserve the tile observations. Inspect `rainfall_quality`, `analytical_rainfall`, `daily_quality`, `analytical_daily_rainfall` and the corresponding exclusion fields. The original `daily_status` reports numeric parsing only. Use the quality fields for eligibility.
- `canonical_rainfall.csv` keeps the first copy of identical source days and retains all conflicting versions with their analytical values withheld. The source tables retain every duplicate pointer. `negative_hours.csv` lists all negative source slots before consolidation.
- The model loader rejects conflicting station-days. The display retains their source pointers, marks the station unavailable and excludes it from averaging. Repeated matching observations contribute once. Partial station availability changes the denominator. No weighting, filling or model retraining occurred.
- The model panel uses calendar days. The display lists dates found in the station file and keeps a null aggregate if that date has no eligible stations.

## Independent historical CSV

The raw CSV is unchanged. `historical_rows.csv` preserves all decoded fields of the four-column source, row numbers, parsed values, signatures and exclusion reasons. The original audit reports coverage and source extrema. Only `historical_analytical.csv` is intended for numerical analysis.

Keys are the original station string and parsed day-first date. The audit classifies versions by district and rainfall. A differing version excludes the entire key, including repeated copies within that conflict. The analytical step additionally requires identical decoded fields before consolidating matching rows. For example, textually different 2 and 2.00 are withheld for review even though they parse equally. Missing keys and invalid measurements are ineligible. Each retained key points to all contributing source rows. Historical observations remain separate from RTFF and the model.

## P0-C diagnostic

The [measurement check](measurement_dictionary.md) compares retained daily fields with 24 eligible slots linked to the same original record. It reports 220 differences among 3,629 comparable records. This narrower completeness check is separate from the P0-B diagnostic over available slots. The original source daily policy continues to govern the [feature panel](feature_engineering.md).
