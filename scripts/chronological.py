"""Expanding-window research evaluation, with no model writes or historical test fitting."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import risk_config as cfg
from risk_features import FEATURE_COLUMNS, build_daily_panel, build_features
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from train_risk_model import choose_threshold, train_xgboost

DEV_END = pd.Timestamp("2024-11-20")
OUTER_START = pd.Timestamp("2023-04-01")
DAY = pd.Timedelta(days=1)
GAP = 14
VALIDATION_DAYS = 90
MODELS = {"dummy_prior": "p_dummy", "logistic_regression": "p_logreg", "xgboost": "p_xgboost"}


@dataclass(frozen=True)
class Fold:
    name: str
    fit_end: pd.Timestamp
    validation_start: pd.Timestamp
    validation_end: pd.Timestamp
    start: pd.Timestamp
    end: pd.Timestamp


@dataclass
class Fit:
    fold: Fold
    settings: dict
    predictions: pd.DataFrame
    xgboost: object


def folds() -> list[Fold]:
    """All boundaries refer to target dates. Each previous target precedes the next lookback."""
    result = []
    for start in pd.date_range(OUTER_START, DEV_END, freq="QS"):
        end = min(start + pd.offsets.QuarterEnd(), DEV_END)
        val_end = start - (GAP + 1) * DAY
        val_start = val_end - (VALIDATION_DAYS - 1) * DAY
        fit_end = val_start - (GAP + 1) * DAY
        result.append(Fold(str(start.to_period("Q")), fit_end, val_start, val_end, start, end))
    return result


def validate_development(wide: pd.DataFrame) -> None:
    expected = pd.date_range(cfg.WINDOW_START, DEV_END)
    if cfg.HORIZON_DAYS != 1 or not wide.index.equals(expected):
        raise ValueError("Expected the exact pre-test daily calendar and a one-day horizon")
    if list(wide.columns) != cfg.PROJECT_STATIONS:
        raise ValueError("Expected the four configured station columns in order")
    values = wide.to_numpy(dtype=float)
    if np.isinf(values).any() or (values < 0).any():
        raise ValueError("Only eligible nonnegative readings or missing values are allowed")


def feature_matrix(wide: pd.DataFrame) -> pd.DataFrame:
    """Index backward-looking features by the next day's target date."""
    long = (
        wide.rename_axis("date")
        .reset_index()
        .melt(id_vars="date", var_name="station", value_name="rainfall_value")
    )
    features = build_features(build_daily_panel(long))
    features.index = features.index + DAY
    features.index.name = "target_date"
    return features


def composition(wide: pd.DataFrame) -> pd.Series:
    return wide.notna().apply(lambda r: "+".join(r.index[r]) or "none", axis=1)


def predict(model, features: pd.DataFrame) -> np.ndarray:
    """Do not suppress a prediction on the basis of tomorrow's missing outcome."""
    mask = features.rainfall_today.notna()
    scores = np.full(len(features), np.nan)
    if mask.any():
        scores[mask] = model.predict_proba(features.loc[mask, FEATURE_COLUMNS])[:, 1]
    return scores


def _describe(labels: pd.Series) -> dict:
    return {"eligible": len(labels), "positives": int(labels.sum())}


def fit_fold(wide: pd.DataFrame, fold: Fold) -> Fit:
    validate_development(wide)
    if fold not in folds():
        raise ValueError("Expected one of the prespecified pre-test folds")
    x = feature_matrix(wide)
    observed = wide.mean(axis=1)
    period = observed.loc[: fold.fit_end].dropna()
    cutoff = float(period.quantile(cfg.STRESS_PERCENTILE))
    if not np.isfinite(cutoff) or cutoff <= 0:
        raise ValueError("Empty fit window or degenerate stress cutoff")
    y = (observed >= cutoff).astype(float).where(observed.notna())
    eligible = y.reindex(x.index).where(x.rainfall_today.notna()).dropna().astype(int)
    train = eligible.loc[: fold.fit_end]
    val = eligible.loc[fold.validation_start : fold.validation_end]
    if train.nunique() != 2 or val.empty:
        raise ValueError("Fit needs both classes and validation needs observed pairs")
    xtr, xval = x.loc[train.index], x.loc[val.index]
    dummy = DummyClassifier(strategy="prior").fit(xtr, train)
    # Only the existing logistic comparator imputes engineered features.
    # No station or outcome is populated from this pipeline.
    logreg = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(max_iter=2000, random_state=cfg.RANDOM_SEED),
    )
    logreg.fit(xtr, train)
    xgb, params, best = train_xgboost(xtr, train, xval, val)
    models = {"dummy_prior": dummy, "logistic_regression": logreg, "xgboost": xgb}
    evaluation = x.loc[fold.start : fold.end]
    targets = evaluation.index
    features = targets - DAY
    settings = {
        "fold": fold.name,
        "fit_first_target": str((x.index.min()).date()),
        "fit_last_target": str(fold.fit_end.date()),
        "fit": _describe(train),
        "validation_first_target": str(fold.validation_start.date()),
        "validation_last_target": str(fold.validation_end.date()),
        "validation": _describe(val),
        "first_target": str(fold.start.date()),
        "last_target": str(fold.end.date()),
        "stress_cutoff": cutoff,
        "stress_reference_days": len(period),
        "decision_cutoffs": {},
        "xgboost_params": params,
        "best_iteration": best,
    }
    available = composition(wide)
    result = pd.DataFrame(
        {
            "fold": fold.name,
            "date": features,
            "target_date": targets,
            "rainfall_today": evaluation.rainfall_today.to_numpy(),
            "stress_quantity_next": observed.loc[targets].to_numpy(),
            "stress_cutoff": cutoff,
            "y_true": y.loc[targets].to_numpy(),
            "station_count": evaluation.station_count_available.to_numpy(),
            "stations": available.loc[features].to_numpy(),
            "target_stations": available.loc[targets].to_numpy(),
            "target_station_count": wide.loc[targets].notna().sum(axis=1).to_numpy(),
        }
    )
    for name, model in models.items():
        column = MODELS[name]
        decision = choose_threshold(val, model.predict_proba(xval)[:, 1])
        settings["decision_cutoffs"][name] = decision
        result[column] = predict(model, evaluation)
        result[column + "_cutoff"] = decision
    return Fit(fold, settings, result, xgb)
