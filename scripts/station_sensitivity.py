"""Matched, fixed-model station perturbations on development forecasts only."""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from chronological import DAY, Fit, feature_matrix, folds, predict, validate_development
from risk_config import PROJECT_STATIONS
from risk_profiles import PROFILES
from stress_metrics import classify, persistence

OUTAGE_DAYS = 14


def variants(wide: pd.DataFrame):
    """A strict subset needs every selected station. Omission uses remaining observations."""
    validate_development(wide)
    yield "complete_four", wide.dropna().reindex(wide.index)
    for size in (1, 2):
        for group in combinations(PROJECT_STATIONS, size):
            selected = wide.loc[:, list(group)]
            yield "only:" + "+".join(group), selected.dropna().reindex(wide.index)
    for station in PROJECT_STATIONS:
        yield "omit:" + station, wide.drop(columns=station)
    unavailable = np.zeros(len(wide), dtype=bool)
    for fold in folds():
        first = fold.start - DAY
        unavailable |= (wide.index >= first) & (wide.index < first + OUTAGE_DAYS * DAY)
    for station in PROJECT_STATIONS + ["network"]:
        panel = wide.copy()
        panel.loc[unavailable, panel.columns if station == "network" else station] = np.nan
        yield "outage:" + station, panel


def geographic_comparisons(stations: dict) -> dict:
    """Map the two geographic orderings to predetermined, unweighted comparisons."""
    if stations["status"] != "checked":
        return {"status": "BLOCKED"}
    result = {"status": "checked"}
    for measure in ("ward_distance_m", "centroid_distance_m"):
        order = sorted(PROJECT_STATIONS, key=lambda key: stations["locations"][key][measure])
        pair = [key for key in PROJECT_STATIONS if key in order[:2]]
        result[measure] = {
            "ordered": order,
            "single": "only:" + order[0],
            "pair": "only:" + "+".join(pair),
            "leave_nearest_out": "omit:" + order[0],
        }
    return result


def _mean_delta(a, b, mask):
    return float(np.abs(a[mask] - b[mask]).mean()) if mask.any() else None


def compare(reference: pd.DataFrame, scores: np.ndarray, rainfall: pd.Series) -> dict:
    """Score against original targets. Compute counterfactual target changes separately."""
    base = reference.p_xgboost.to_numpy()
    y = reference.y_true.to_numpy()
    cutoffs = reference.p_xgboost_cutoff.to_numpy()
    matched = np.isfinite(base) & np.isfinite(scores) & np.isfinite(y)
    observed = rainfall.loc[reference.date].to_numpy()
    next_day = rainfall.loc[reference.target_date].to_numpy()
    proxy_pairs = np.isfinite(next_day) & np.isfinite(y)
    proxy = next_day >= reference.stress_cutoff.to_numpy()
    altered = reference.assign(p_xgboost=scores)
    return {
        "classifier": classify(y, scores, cutoffs),
        "matched_baseline": classify(y[matched], base[matched], cutoffs[matched]),
        "mean_absolute_score_change": _mean_delta(base, scores, matched),
        "mean_absolute_rainfall_change": _mean_delta(
            reference.rainfall_today.to_numpy(), observed, matched
        ),
        "decision_flips": int((matched & ((scores >= cutoffs) != (base >= cutoffs))).sum()),
        "proxy_pairs": int(proxy_pairs.sum()),
        "proxy_gained": int((proxy_pairs & proxy & (y == 0)).sum()),
        "proxy_lost": int((proxy_pairs & ~proxy & (y == 1)).sum()),
        "by_fold": {
            key: classify(part.y_true, part.p_xgboost, part.p_xgboost_cutoff, calibration=False)
            for key, part in altered.groupby("fold")
        },
        "persistence": {name: persistence(altered, config) for name, config in PROFILES.items()},
    }


def sensitivity(wide: pd.DataFrame, fits: list[Fit]) -> tuple[dict, pd.DataFrame]:
    if [fit.fold for fit in fits] != folds():
        raise ValueError("Missing, repeated or out-of-order fold")
    reference = pd.concat([fit.predictions for fit in fits], ignore_index=True)
    days = reference[["date", "target_date", "fold", "y_true", "p_xgboost", "p_xgboost_cutoff"]].copy()
    report = {"available": compare(reference, reference.p_xgboost.to_numpy(), wide.mean(axis=1))}
    for name, panel in variants(wide):
        features = feature_matrix(panel)
        scores = np.concatenate(
            [predict(fit.xgboost, features.loc[fit.predictions.target_date]) for fit in fits]
        )
        days[name] = scores
        report[name] = compare(reference, scores, panel.mean(axis=1))
    return report, days
