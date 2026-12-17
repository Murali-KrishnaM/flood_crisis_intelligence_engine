# Chronological rainfall-stress reassessment

**P0-C expanding evaluation v1, 17 December 2026.** The target is high next-day rainfall stress. There is no flood label. These are retrospective development estimates. No new model was saved, selected for use or substituted into Flask.

[Protocol and split settings](p0c/protocol.json) · [Classifier metrics](p0c/classifier.csv) · [Calibration](p0c/calibration.csv) · [Station comparisons](p0c/station_sensitivity.csv) · [Persistence](p0c/persistence.csv)

## Evaluation design

The [feature contract](feature_engineering.md) fixes t and t+1. `scripts/reassessment.py` checks the daily input against the preserved baseline digest. The existing loader validates the file before date filtering. Only 1 April 2022 through 20 November 2024 enter development. Feature days stop on 19 November for the last evaluation target. The original test covers target dates 21 November 2024 through 10 May 2025. The script opens its stored predictions and decisions for descriptive verification after all fitting and perturbation experiments.

**ML1 · Supported.** `scripts/chronological.py` constructs seven non-overlapping outer calendar windows after one year of observations. The last quarter is partial. The fit starts at target 2 April 2022. The preceding inner validation block has 90 target days. Fourteen target days are omitted between fit and inner validation and between inner validation and the outer window. This places the last preceding label before the earliest 14-day feature window. Observations available through t remain usable as lag history. Later folds may learn from earlier development windows. No observation is shuffled.

- Each fold uses the fit-period 90th percentile of the observed available-station mean. This fixed stress cutoff defines both internal and outer labels. Target definitions therefore differ between folds.
- The prevalence comparator uses the fit positive rate. The existing logistic comparator fits its median feature imputer and standardization on the fit rows only, then fits logistic regression with a 2,000 iteration limit. No raw station observation or target is imputed.
- XGBoost uses the Phase I helper, 400 maximum trees, depth 3, learning rate 0.05, row and column sampling 0.8, minimum child weight 2, L2 weight 1, histogram method, one job and seed 42. The inner validation set controls early stopping after 40 rounds without improvement in XGBoost `aucpr`. If validation has only one class, early stopping is disabled. A degenerate fit or empty validation raises an error.
- Each model's **classification cutoff** maximizes inner validation F1 on 0.05 through 0.95 in steps of 0.05. The original routine keeps the first strict improvement and uses 0.5 when none occurs. The same validation data support stopping and classification, a source of uncertainty. No outer scores are used to choose a cutoff. Neither trigger profile is tuned.

### Fold results

All dates are inclusive target dates. Counts are positive targets / evaluated days. Cutoffs in the fourth column use unverified source units. The fifth column is a probability. The [protocol](p0c/protocol.json) records exact values, other classifier cutoffs, fit and validation counts and best iterations.

| Outer targets | Fit through | Inner validation | Stress cutoff | XGB cutoff | Count | Prior AP | Logistic AP | XGB AP |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Apr–Jun 2023 | 2022-12-03 | 2022-12-18 – 2023-03-17 | 9.9467 | 0.05 | 4 / 91 | .0440 | .1623 | .1323 |
| Jul–Sep 2023 | 2023-03-04 | 2023-03-19 – 2023-06-16 | 8.7600 | 0.15 | 23 / 92 | .2500 | .3597 | .3745 |
| Oct–Dec 2023 | 2023-06-04 | 2023-06-19 – 2023-09-16 | 5.4800 | 0.15 | 26 / 92 | .2826 | .4200 | .4678 |
| Jan–Mar 2024 | 2023-09-04 | 2023-09-19 – 2023-12-17 | 7.9533 | 0.10 | 1 / 91 | .0110 | .2000 | .1429 |
| Apr–Jun 2024 | 2023-12-04 | 2023-12-19 – 2024-03-17 | 14.3633 | 0.05 | 3 / 91 | .0330 | .4232 | .0993 |
| Jul–Sep 2024 | 2024-03-04 | 2024-03-19 – 2024-06-16 | 10.5348 | 0.10 | 8 / 92 | .0870 | .1355 | .1044 |
| Oct–20 Nov 2024 | 2024-06-04 | 2024-06-19 – 2024-09-16 | 9.0667 | 0.10 | 14 / 51 | .2745 | .5266 | .3803 |

**ML2 · Supported.** There are 600 unique forecasts and 79 positive targets. The pooled rows below retain each forecast's own classification cutoff. AP is average precision, the step-weighted precision–recall measure used by scikit-learn and called `pr_auc` in the archive. Brier is mean squared probability error. Blank CSV cells and JSON nulls mean undefined, including ROC-AUC for one-class samples or precision with no positive decisions.

| Model | AP | ROC-AUC | Precision | Recall | F1 | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---|
| Training prevalence | .0937 | .2391 | .1317 | 1.0000 | .2327 | .1154 | 0 / 521 / 0 / 79 |
| Logistic regression | .3476 | .7905 | .2264 | .6076 | .3299 | .1034 | 357 / 164 / 31 / 48 |
| XGBoost | .3235 | .7421 | .1756 | .5823 | .2698 | .1076 | 305 / 216 / 33 / 46 |

A constant score within each fold gives prevalence AP and 0.5 ROC-AUC there. Pooling different fit prevalences orders whole quarters and produces the lower pooled comparator ROC-AUC. Classification at the validation cutoff also predicts every day positive for the prior comparator and for XGBoost in the first window. Three validation windows contain only one positive day. These observations caution against interpreting the pooled ranks as model selection evidence.

**ML3 · Supported.** Equal-width calibration bands include the left endpoint and put 1 in the last band. XGBoost scores below 0.1 averaged 0.0804 on 400 days with observed frequency 0.0600. The next band averaged 0.1274 on 161 days with frequency 0.2484. Only four days reached 0.3. No probability correction was fitted. On target months January–May, June–September and October–December, XGBoost AP was .1303, .2531 and .4550 with 2/213, 37/244 and 40/143 positives. The January–May ROC-AUC of .9514 rests on just two positives. The future-perturbation test, gap checks and independent rank calculations found no use of outer labels in fitting.

## Availability and geography

**ML4 · Supported.** The original feature-day counts confirm substantial composition changes. Each row totals its original split size. The same station sites recur across time. These results cannot estimate transfer to unseen locations.

| Split | One station | Two | Three | Four |
|---|---:|---:|---:|---:|
| Original train | 17 | 123 | 314 | 340 |
| Original validation | 0 | 0 | 2 | 168 |
| Original test | 2 | 0 | 0 | 169 |
| Rolling outer windows | 14 | 61 | 86 | 439 |

The [classifier table](p0c/classifier.csv) gives all three models by season, fold, station count and exact feature-day and target-day station combinations. These are descriptive strata. Target-day availability is never a predictor. Four stations on both days leave 429 outer pairs, with original XGBoost AP .3896. Four on feature day alone leave 439.

**ML5 · Supported for fixed-model perturbations.** `scripts/station_sensitivity.py` keeps each fold's fitted XGBoost, decision cutoff and original next-day label. It rebuilds the full feature history for every scenario. Complete-four, four singletons and six fixed pairs require all selected stations on each observation day. Omitting one station uses the remaining available observations. Outages remove one station or all four for the first 14 feature dates of each quarter's evaluated forecasts. This includes the day preceding the quarter. The missing history also affects later lags. No synthetic measurements are supplied. A date without inputs produces a missing score and breaks persistence.

| Scenario | Scored | Scenario AP | Original AP on same dates | Decision changes |
|---|---:|---:|---:|---:|
| Available observations | 600 | .3235 | .3235 | 0 |
| Complete four, including historical lags computed from complete days only | 439 | .3980 | .4062 | 1 |
| CHN13Z178WG alone | 596 | .3382 | .3236 | 72 |
| CHN13Z178WG and Taramani | 504 | .4290 | .3989 | 66 |
| Omit Anna University | 600 | .3169 | .3235 | 14 |
| Omit Taramani | 598 | .3191 | .3235 | 7 |
| Omit CHN13Z178WG | 588 | .3012 | .3314 | 7 |
| Omit NIOT | 600 | .3319 | .3235 | 16 |
| Whole network outages | 502 | .3514 | .3483 | 8 |

The [21-row sensitivity table](p0c/station_sensitivity.csv) includes all scenarios, coverage, score and rainfall differences, paired Brier scores and demo-profile episode counts. `proxy_pairs` counts independently comparable target days. `proxy_gained` and `proxy_lost` show how the label itself would change under the alternative next-day mean with the original stress cutoff. For example, omitting CHN13Z178WG would add three and remove eleven positive labels in 588 comparable target days. Those hypothetical labels never enter the performance calculation. Matched dates remove the coverage mismatch within each pair of scores, while seasonal selection and dependence between stations remain.

**ML6 · Partially supported.** Both [geographic orderings](gis_and_hydrology.md) place CHN13Z178WG and Taramani first and second. The nearest pair changes 66 decisions but loses 96 forecasts. This measures sensitivity to observed inputs. It establishes neither an optimal network nor a Ward 177 rainfall proxy. No geographic weights, new selection rule or retraining on simulated failures were applied.

## Preserved historical benchmark

**ML7 · Supported.** `benchmark()` verifies hashes, dates, recorded cutoffs and original test confusion matrices. It recomputes all six scalar metrics from the stored scores with an absolute 0.0000001 tolerance for serialization. The positive count is 11 of 171. The three decision cutoffs are 0.05, 0.20 and 0.10 in table order.

| Model | AP | ROC-AUC | Precision | Recall | F1 | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---|
| Training prevalence | .0643 | .5000 | .0643 | 1.0000 | .1209 | .0615 | 0 / 160 / 0 / 11 |
| Logistic regression | .2517 | .7543 | .4000 | .1818 | .2500 | .0551 | 157 / 3 / 9 / 2 |
| XGBoost | .2455 | .7224 | .1000 | .3636 | .1569 | .0593 | 124 / 36 / 7 / 4 |

The original test is already examined. No threshold choice, early stopping, model comparison for selection or operational recommendation relies on it. The development results also reuse the historical Phase I research population. No prospective validation, spatial holdout or independent test set was created. Operational superiority and warning performance remain **Unverified**.

[Independent episode evaluation](trigger_and_replay.md) uses the fixed profile rules. [Reproduction instructions](reproducibility.md) explain the local detailed outputs and aggregate tables.
