"""Fixed station subsets, simulated outages, and matched comparison checks."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from chronological import DAY, DEV_END, feature_matrix, folds
from risk_config import PROJECT_STATIONS, WINDOW_START
from station_sensitivity import compare, geographic_comparisons, variants


def all_stations():
    return pd.DataFrame(
        [[1, 2, 3, 4]] * len(pd.date_range(WINDOW_START, DEV_END)),
        columns=PROJECT_STATIONS,
        index=pd.date_range(WINDOW_START, DEV_END),
        dtype=float,
    )


def test_all_masks_leave_inputs_and_all_unaffected_days_intact():
    original = all_stations()
    original.iloc[4, 0] = np.nan
    cases = dict(variants(original))
    assert len(cases) == 20
    assert cases["complete_four"].iloc[4].isna().all()
    a, b = PROJECT_STATIONS[:2]
    assert cases[f"only:{a}+{b}"].iloc[4].isna().all()
    assert cases[f"only:{b}"].iloc[4].mean() == 2
    assert cases[f"omit:{a}"].iloc[4].mean() == 3
    assert cases[f"omit:{b}"].iloc[4].mean() == 3.5
    assert original.iloc[4].notna().sum() == 3 and original.iloc[6].sum() == 10
    assert cases["outage:network"].isna().all(axis=1).sum() == 14 * 7
    prior = folds()[0].start - DAY
    masked = cases[f"outage:{a}"]
    assert masked.loc[prior - DAY, a] == 1
    assert masked.loc[prior : prior + 13 * DAY, a].isna().all()
    assert masked.loc[prior + 14 * DAY, a] == 1
    assert feature_matrix(masked).loc[prior + 15 * DAY, "rainfall_lag_1"] == 3


def test_matched_comparison_scores_frozen_reference_and_quantifies_changed_proxy():
    days = pd.date_range("2023-04-01", periods=4)
    reference = pd.DataFrame(
        {
            "date": days - DAY,
            "target_date": days,
            "y_true": [1, 0, 0, 1],
            "rainfall_today": [2, 4, 0, 1],
            "p_xgboost": [0.7, 0.3, 0.1, 0.7],
            "p_xgboost_cutoff": [0.5] * 4,
            "stress_cutoff": [4] * 4,
            "fold": ["q"] * 4,
        }
    )
    altered = pd.Series([2, 3, np.nan, 5, 6], index=pd.date_range(days[0] - DAY, periods=5))
    result = compare(reference, np.array([0.3, 0.3, np.nan, 0.8]), altered)
    assert result["classifier"]["confusion"] == [[1, 0], [1, 1]]
    assert result["matched_baseline"]["confusion"] == [[1, 0], [0, 2]]
    assert result["classifier"]["unscored"] == 1
    assert result["proxy_pairs"] == 3
    assert result["proxy_gained"] == result["proxy_lost"] == 1
    assert result["persistence"]["phase1_demo_v1"]["missing_scores"] == 1
    assert reference.y_true.tolist() == [1, 0, 0, 1]


def test_geographic_sensitivity_requires_validated_coordinates():
    assert geographic_comparisons({"status": "BLOCKED"})["status"] == "BLOCKED"
    distances = {
        "status": "checked",
        "locations": {
            key: {"ward_distance_m": n, "centroid_distance_m": 8 - n}
            for n, key in enumerate(PROJECT_STATIONS)
        },
    }
    result = geographic_comparisons(distances)
    assert result["ward_distance_m"]["single"] == "only:" + PROJECT_STATIONS[0]
    assert result["centroid_distance_m"]["single"] == "only:" + PROJECT_STATIONS[-1]
    assert result["centroid_distance_m"]["pair"] == "only:" + "+".join(PROJECT_STATIONS[-2:])
