"""Classifier and persistence known answers on the target calendar."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from risk_profiles import DEMO, LEGACY, PROFILES
from stress_metrics import classify, persistence


def history(scores, labels):
    dates = pd.date_range("2023-01-01", periods=len(scores))
    return pd.DataFrame(
        {
            "date": dates,
            "target_date": dates + pd.Timedelta(days=1),
            "p_xgboost": scores,
            "y_true": labels,
        }
    )


def test_probabilities_use_per_row_threshold_and_fixed_calibration_bins():
    result = classify([0, 1, 0, 1], [0, 0.1, 0.2, 1], [0.1, 0.1, 0.3, 0.95])
    assert result["confusion"] == [[2, 0], [0, 2]]
    assert result["f1"] == result["precision"] == result["recall"] == 1
    assert result["average_precision"] == pytest.approx((1 + 2 / 3) / 2)
    assert result["roc_auc"] == 0.75
    assert result["brier"] == pytest.approx((0.9**2 + 0.2**2) / 4)
    assert [b["n"] for b in result["calibration"]] == [1, 1, 1, 0, 0, 0, 0, 0, 0, 1]
    assert result["calibration"][1]["observed"] == 1


def test_absent_predictions_and_one_class_are_explicit():
    result = classify([0, 0, 1, np.nan], [0.1, 0, np.nan, 0.2], 0.5)
    assert (result["rows"], result["n"], result["unscored"], result["unlabelled"]) == (4, 2, 1, 1)
    assert result["roc_auc"] is result["average_precision"] is result["recall"] is None
    assert result["precision"] is result["f1"] is None
    assert classify([1], [np.nan], 0.1)["brier"] is None


@pytest.mark.parametrize(
    "values",
    [
        ([1], [1.1], 0.1),
        ([3], [0], 0.1),
        ([1], [0.5], np.nan),
        ([1], [0.5, 0.3], 0.2),
        ([1], [np.inf], 0.1),
    ],
)
def test_bad_values_rejected(values):
    with pytest.raises(ValueError):
        classify(*values)


def test_matched_missed_false_and_delayed_sequences():
    df = history([0.15, 0.16, 0.17, 0.2, 0, 0.4, 0.4, 0.4, 0, 0], [0, 1, 1, 0, 0, 0, 0, 0, 0, 1])
    result = persistence(df, PROFILES[DEMO])
    assert result["active_days"] == 3
    assert result["episodes"] == 2
    assert result["false_active_days"] == 2
    assert result["false_episodes"] == 1
    assert result["detected"] == result["missed"] == 1
    assert result["activation_wait_days"] == [2, 2]
    assert result["duration_days"] == [2, 1]
    assert result["activation_minus_onset_days"] == [1]
    assert result["issue_lead_days"] == [0]
    assert result["stress_sequences"][0]["start"] == "2023-01-03"
    assert persistence(df, PROFILES[LEGACY])["detected"] == 0


def test_warm_history_and_early_activation():
    df = history([0.2] * 6, [0, 0, 0, 0, 1, 1])
    result = persistence(df, PROFILES[DEMO], start="2023-01-05")
    assert result["active_days"] == 3
    assert result["carry_in"] == 1
    assert result["activation_wait_days"] == []
    assert result["activation_minus_onset_days"] == [-2]
    assert result["issue_lead_days"] == [3]


def test_missing_and_gaps_break_streaks_and_unlabelled_is_not_false():
    df = history(
        [0.2, 0.2, np.nan, 0.2, 0.2, 0.2, 0.2, 0.2, 0.2], [0, 0, 1, 1, 1, 1, 0, 0, np.nan]
    ).drop(index=5)
    result = persistence(df, PROFILES[DEMO])
    assert result["missing_scores"] == result["missing_dates"] == 1
    assert result["episodes"] == result["unresolved_episodes"] == 1
    assert result["false_episodes"] == result["false_active_days"] == 0
    assert result["missed"] == 1


def test_wrong_horizon_and_invalid_labels_do_not_shift_evaluation():
    df = history([0, 1], [1, 0])
    with pytest.raises(ValueError):
        persistence(df.assign(target_date=df.date), PROFILES[DEMO])
    with pytest.raises(ValueError):
        persistence(df.assign(y_true=[0, 2]), PROFILES[DEMO])
    with pytest.raises(ValueError):
        persistence(df.iloc[::-1], PROFILES[DEMO])
