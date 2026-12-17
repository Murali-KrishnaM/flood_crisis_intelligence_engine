"""Aggregate review tables. Daily observations and predictions remain local."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from research_evidence import save_report
from risk_profiles import DEMO


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _metrics(row: dict) -> dict:
    (tn, fp), (fn, tp) = row["confusion"]
    values = {key: value for key, value in row.items() if key not in ("confusion", "calibration")}
    return dict(**values, tn=tn, fp=fp, fn=fn, tp=tp)


def _groups(analysis: dict):
    yield "pooled", "all", analysis["pooled"]
    yield "complete_feature_and_target", "four", analysis["complete_feature_and_target"]
    for group in ("by_fold", "by_season", "by_station_count", "by_composition", "by_target_composition"):
        for key, models in analysis.get(group, {}).items():
            yield group, key, models


def write_tables(folder: Path, report: dict) -> None:
    classifiers, bins, episodes, comparisons = [], [], [], []
    for scope in ("development", "benchmark"):
        analysis = report[scope]
        for group, name, models in _groups(analysis):
            for model, row in models.items():
                keys = {"scope": scope, "group": group, "name": name, "model": model}
                classifiers.append({**keys, **_metrics(row)})
                bins.extend({**keys, **band} for band in row.get("calibration", []))
        windows = {"pooled": analysis["persistence"], **analysis.get("persistence_by_fold", {})}
        for window, profiles in windows.items():
            for profile, row in profiles.items():
                summary = {
                    k: json.dumps(v, separators=(",", ":")) if isinstance(v, list) else v
                    for k, v in row.items()
                    if k not in ("trigger_episodes", "stress_sequences")
                }
                episodes.append(dict(scope=scope, window=window, profile=profile, **summary))
    for scenario, row in report["sensitivity"].items():
        base = row["matched_baseline"]
        demo = row["persistence"][DEMO]
        comparisons.append(
            {
                "scenario": scenario,
                **_metrics(row["classifier"]),
                "paired_n": base["n"],
                "paired_baseline_ap": base["average_precision"],
                "paired_baseline_brier": base["brier"],
                **{
                    k: row[k]
                    for k in (
                        "mean_absolute_score_change",
                        "mean_absolute_rainfall_change",
                        "decision_flips",
                        "proxy_pairs",
                        "proxy_gained",
                        "proxy_lost",
                    )
                },
                **{
                    "demo_" + k: demo[k]
                    for k in (
                        "active_days",
                        "episodes",
                        "detected",
                        "missed",
                        "false_episodes",
                        "false_active_days",
                    )
                },
            }
        )
    for name, rows in (
        ("classifier", classifiers),
        ("calibration", bins),
        ("persistence", episodes),
        ("station_sensitivity", comparisons),
    ):
        _write(folder / f"{name}.csv", rows)
    protocol = {k: report[k] for k in ("baseline_commit", "protocol", "inputs", "folds", "geography")}
    protocol["benchmark"] = {
        k: report["benchmark"][k]
        for k in (
            "first_target",
            "last_target",
            "decision_cutoffs",
            "stress_cutoff",
            "original_feature_station_counts",
        )
    }
    save_report(folder / "protocol.json", protocol)
