"""Temporal leakage, censoring and paired sensitivity controls."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import chronological as chrono
from risk_config import PROJECT_STATIONS, WINDOW_START


def example():
    dates = pd.date_range(WINDOW_START, chrono.DEV_END)
    rng = np.random.default_rng(42)
    return pd.DataFrame(rng.gamma(0.7, 5, (len(dates), 4)), index=dates, columns=PROJECT_STATIONS)


def test_seven_disjoint_outer_periods_and_embargoes():
    folds = chrono.folds()
    assert len(folds) == 7
    assert folds[0].start == pd.Timestamp("2023-04-01")
    assert folds[-1].end == pd.Timestamp("2024-11-20")
    for fold in folds:
        assert (fold.start - fold.validation_end).days == 15
        assert (fold.validation_start - fold.fit_end).days == 15
        assert (fold.validation_end - fold.validation_start).days == 89
    for left, right in itertools.pairwise(folds):
        assert (right.start - left.end).days == 1
        assert left.fit_end < right.fit_end


@pytest.mark.parametrize(
    "issue", ["holdout", "missing_day", "duplicate", "negative", "bad_station", "reversed", "inf"]
)
def test_development_input_cannot_include_examined_targets_or_broken_calendar(issue):
    wide = example()
    if issue == "holdout":
        wide.loc[pd.Timestamp("2024-11-21")] = 0
    elif issue == "missing_day":
        wide = wide.drop(wide.index[10])
    elif issue == "duplicate":
        wide = pd.concat([wide, wide.iloc[[0]]])
    elif issue == "negative":
        wide.iloc[0, 1] = -1
    elif issue == "bad_station":
        wide = wide.rename(columns={PROJECT_STATIONS[0]: "different"})
    elif issue == "reversed":
        wide = wide.iloc[::-1]
    else:
        wide.iloc[0, 0] = np.inf
    with pytest.raises(ValueError):
        chrono.validate_development(wide)


def test_future_changes_do_not_refit_or_change_earlier_scores():
    wide = example()
    fold = chrono.folds()[0]
    altered = wide.copy()
    altered.loc[fold.start :] += 200
    first = chrono.fit_fold(wide, fold)
    second = chrono.fit_fold(altered, fold)
    assert first.settings == second.settings
    expected = wide.loc[: fold.fit_end].mean(axis=1).quantile(0.9)
    assert first.settings["stress_cutoff"] == pytest.approx(expected)
    assert first.predictions.iloc[0].p_xgboost == second.predictions.iloc[0].p_xgboost
    assert first.predictions.iloc[0].p_logreg == second.predictions.iloc[0].p_logreg
    assert first.predictions.iloc[0].p_dummy == second.predictions.iloc[0].p_dummy
    assert second.predictions.y_true.sum() == len(second.predictions)
    assert not first.predictions.y_true.equals(second.predictions.y_true)


def test_no_target_imputation_or_observation_lookahead():
    wide = example()
    fold = chrono.folds()[0]
    wide.loc[fold.start] = np.nan
    result = chrono.fit_fold(wide, fold)
    days = result.predictions
    assert pd.isna(days.iloc[0].y_true) and not pd.isna(days.iloc[0].p_xgboost)
    assert pd.isna(days.iloc[1].p_xgboost) and not pd.isna(days.iloc[1].y_true)
    assert days.iloc[1].station_count == 0
    assert days.target_date.iloc[0] == fold.start and days.target_date.iloc[-1] == fold.end
    assert (days.target_date - days.date == pd.Timedelta(days=1)).all()


def test_empty_fit_and_degenerate_proxy_are_not_relabelled():
    with pytest.raises(ValueError, match="degenerate"):
        chrono.fit_fold(example() * 0, chrono.folds()[0])
    with pytest.raises(ValueError, match="degenerate"):
        chrono.fit_fold(example() * np.nan, chrono.folds()[0])
