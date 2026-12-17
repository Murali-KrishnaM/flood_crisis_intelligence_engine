"""P0-C offline reassessment of next-day high rainfall stress. Never saves a model."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import risk_config as cfg
import sklearn
import xgboost
from chronological import (
    DAY,
    DEV_END,
    GAP,
    MODELS,
    VALIDATION_DAYS,
    composition,
    fit_fold,
    folds,
)
from reassessment_tables import write_tables
from research_evidence import save_report
from risk_data import load_daily_station_rainfall
from risk_features import FEATURE_COLUMNS
from risk_profiles import PROFILES
from source_provenance import local_digest
from spatial_audit import audit_stations
from station_sensitivity import OUTAGE_DAYS, geographic_comparisons, sensitivity
from stress_metrics import classify, persistence
from ward_boundary import boundary_check

ROOT = cfg.PROJECT_ROOT
RAIN = cfg.DEFAULT_RAINFALL_SOURCE.relative_to(ROOT).as_posix()
PREDICTIONS = "Datasets/processed/model_predictions.csv"
EVALUATION = "Datasets/metadata/model_evaluation.json"
METADATA = "models/model_metadata.json"


def check_digest(root: Path, name: str, recorded: dict) -> str:
    actual = local_digest(root / name)
    if actual != recorded[name]["sha256"]:
        raise ValueError(f"Changed Phase I baseline input: {name}")
    return actual


def _wide(end: pd.Timestamp) -> pd.DataFrame:
    rows, _ = load_daily_station_rainfall(ROOT / RAIN, start=cfg.WINDOW_START, end=end)
    return rows.pivot(index="date", columns="station", values="rainfall_value").reindex(
        index=pd.date_range(cfg.WINDOW_START, end), columns=cfg.PROJECT_STATIONS
    )


def _classifiers(part: pd.DataFrame, bins=True) -> dict:
    return {
        key: classify(part.y_true, part[col], part[col + "_cutoff"], calibration=bins)
        for key, col in MODELS.items()
    }


def _profiles(frame: pd.DataFrame, start=None, end=None) -> dict:
    return {key: persistence(frame, config, start, end) for key, config in PROFILES.items()}


def summarize(frame: pd.DataFrame) -> dict:
    """Group by feature-day availability and target-day season, without refitting."""
    month = frame.target_date.dt.month
    season = np.select([month.between(6, 9), month.between(10, 12)], ["JJAS", "OND"], "JFMAM")
    result = {"pooled": _classifiers(frame)}
    for name, groups in (
        ("by_season", season),
        ("by_station_count", frame.station_count),
        ("by_composition", frame.stations),
        ("by_target_composition", frame.target_stations),
    ):
        result[name] = {str(key): _classifiers(part, False) for key, part in frame.groupby(groups)}
    both = (frame.station_count == 4) & (frame.target_station_count == 4)
    result["complete_feature_and_target"] = _classifiers(frame[both])
    return result


def benchmark() -> dict:
    """Descriptive scoring of stored decisions only. Never called by training."""
    stored = pd.read_csv(ROOT / PREDICTIONS, parse_dates=["date", "target_date"])
    metadata = json.loads((ROOT / METADATA).read_bytes())
    evaluation = json.loads((ROOT / EVALUATION).read_bytes())
    wide = _wide(pd.Timestamp(cfg.WINDOW_END))
    available = composition(wide)
    n = wide.notna().sum(axis=1)
    stored["stations"] = available.loc[stored.date].to_numpy()
    stored["target_stations"] = available.loc[stored.target_date].to_numpy()
    stored["station_count"] = n.loc[stored.date].to_numpy()
    stored["target_station_count"] = n.loc[stored.target_date].to_numpy()
    test = stored[stored.split == "test"].copy()
    if not pd.DatetimeIndex(test.target_date).equals(pd.date_range(DEV_END + DAY, cfg.WINDOW_END)):
        raise ValueError("Historical test dates disagree with the preserved boundary")
    cutoffs = {}
    for name, col in MODELS.items():
        cutoffs[name] = evaluation["models"][name]["decision_threshold"]
        test[col + "_cutoff"] = cutoffs[name]
    result = summarize(test)
    for name, current in result["pooled"].items():
        original = evaluation["models"][name]["splits"]["test"]
        if current["confusion"] != original["confusion_matrix"]["matrix"]:
            raise ValueError(f"Stored classifier confusion matrix mismatch: {name}")
        for key in ("average_precision", "roc_auc", "brier", "precision", "recall", "f1"):
            reference = original["pr_auc" if key == "average_precision" else key]
            if not np.isclose(current[key], reference, atol=1e-7, rtol=0):
                raise ValueError(f"Stored classifier metric mismatch: {name}/{key}")
    result.update(
        decision_cutoffs=cutoffs,
        stress_cutoff=metadata["target_definition"]["stress_threshold_source_units"],
        first_target=str(test.target_date.min().date()),
        last_target=str(test.target_date.max().date()),
        persistence=_profiles(stored, test.target_date.min(), test.target_date.max()),
        original_feature_station_counts={
            key: {str(k): int(v) for k, v in part.station_count.value_counts().items()}
            for key, part in stored.groupby("split")
        },
    )
    return result


def _version() -> dict:
    return {
        "analysis": "p0c-expanding-v1",
        "model_scope": "next-day high_rainfall_stress",
        "seed": cfg.RANDOM_SEED,
        "stations": cfg.PROJECT_STATIONS,
        "features": FEATURE_COLUMNS,
        "fit_start_observation": cfg.WINDOW_START,
        "rainy_day_source_cutoff": cfg.RAINY_DAY_THRESHOLD,
        "stress_percentile": cfg.STRESS_PERCENTILE,
        "rolling_min_fraction": cfg.MIN_OBS_FRACTION,
        "validation_days": VALIDATION_DAYS,
        "gap_days": GAP,
        "outage_days": OUTAGE_DAYS,
        "logistic_regression": "median feature imputer, standardized, lbfgs, C=1, max_iter=2000",
        "dummy_prior": "training prevalence",
        "profiles": {k: asdict(v) for k, v in PROFILES.items()},
        "libraries": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
        },
    }


def run(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    evidence = json.loads((ROOT / "docs/baseline-03515bd.json").read_bytes())
    hashes = {RAIN: check_digest(ROOT, RAIN, evidence["artifacts"])}
    wide = _wide(DEV_END)
    fits = [fit_fold(wide, fold) for fold in folds()]
    forecasts = pd.concat([fit.predictions for fit in fits], ignore_index=True)
    development = summarize(forecasts)
    development.update(
        by_fold={fit.fold.name: _classifiers(fit.predictions) for fit in fits},
        persistence=_profiles(forecasts),
        persistence_by_fold={f.name: _profiles(forecasts, f.start, f.end) for f in folds()},
    )
    scenarios, scores = sensitivity(wide, fits)
    spatial = boundary_check(ROOT / "Datasets/research/p0c")
    stations = audit_stations(ROOT, spatial.focus, published=spatial.published)
    geography = geographic_comparisons(stations)
    geography["station_sources"] = stations.get("sources", {})
    geography["source_registry_sha256"] = local_digest(ROOT / "docs/p0c/sources.json")
    # Stop all fitting and perturbations before opening the historical scores.
    for name in (PREDICTIONS, EVALUATION, METADATA, "models/xgboost_model.json"):
        hashes[name] = check_digest(ROOT, name, evidence["artifacts"])
    report = {
        "protocol": _version(),
        "baseline_commit": evidence["head"],
        "inputs": hashes,
        "folds": [fit.settings for fit in fits],
        "development": development,
        "sensitivity": scenarios,
        "geography": geography,
        "benchmark": benchmark(),
    }
    forecasts.to_csv(output / "predictions.csv", index=False, mode="x")
    scores.to_csv(output / "station_scores.csv", index=False, mode="x")
    write_tables(output, report)
    save_report(output / "evaluation.json", report)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="fresh research directory")
    args = parser.parse_args(argv)
    try:
        report = run(args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("Development predictions only, no model saved.")
    print(json.dumps(report["development"]["pooled"]["xgboost"], indent=2))
    print(f"Report saved in {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
