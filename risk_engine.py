"""Serve historical XGBoost scores under a single explicit trigger interpretation."""
from __future__ import annotations

from datetime import date as calendar_date
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from scripts import risk_profiles as profiles
from scripts.risk_trigger import load_prediction_history, process_prediction_history


@lru_cache(maxsize=4)
def _history(path: Path, digest: str, config: profiles.TriggerConfig) -> pd.DataFrame:
    """Cache by file content and immutable thresholds. Never mix profiles."""
    predictions = load_prediction_history(path)
    if predictions.empty:
        raise ValueError("Empty prediction history")
    return process_prediction_history(predictions, config)


def _row(row: pd.Series) -> dict[str, Any]:
    return {
        "date": row["date"].strftime("%Y-%m-%d"),
        "risk_score": None if pd.isna(row["risk_score"]) else float(row["risk_score"]),
        "severity": row["severity"],
        "trigger_active": bool(row["trigger_active"]),
        "consecutive_high_count": int(row["consecutive_high_count"]),
        "trigger_reason": row["trigger_reason"],
        "source": "model_predictions.csv",
        "model_mode": "XGBoost",
    }


class RiskEngine:
    def __init__(self, data_service):
        self.ds = data_service
        self.predictions = data_service.processed / "model_predictions.csv"
        self.project_config = data_service.metadata / "trigger_config.json"

    def _snapshot(self, profile: str | None):
        config = None
        try:
            selection = profiles.select(profile, project_config=self.project_config)
            config = selection.describe()
            digest = profiles.sha256(self.predictions)
            frame = _history(self.predictions, digest, selection.config)
            return {"status": "ok", "config": config, "dataset_sha256": digest}, frame
        except OSError as exc:
            error = f"Cannot read {Path(exc.filename).name if exc.filename else 'risk input'}"
        except (ValueError, TypeError) as exc:
            error = str(exc)
        return {"status": "degraded", "config": config, "error": error}, None

    def configuration(self, profile=None):
        return self._snapshot(profile)[0]

    def history(self, days: int = 90, profile=None) -> dict[str, Any]:
        info, full = self._snapshot(profile)
        if full is None:
            return {**info, "dates": [], "scores": [], "severities": [], "trigger_active": None}
        df = full.tail(days)
        return {
            **info,
            "dates": df["date"].dt.strftime("%Y-%m-%d").tolist(),
            "scores": [None if pd.isna(v) else float(v) for v in df["risk_score"]],
            "severities": df["severity"].tolist(),
            "trigger_active": df["trigger_active"].tolist(),
        }

    def current_risk(self, profile=None) -> dict[str, Any]:
        info, full = self._snapshot(profile)
        if full is None:
            return {**info, "risk_score": None, "severity": "NO_DATA", "date": None,
                    "trigger_active": None, "consecutive_high_count": None,
                    "trigger_reason": info["error"], "source": "unavailable", "model_mode": "unavailable"}
        return {**info, **_row(full.iloc[-1])}

    def replay(self, date: str | None = None, profile=None, *, cutoff: str | None = None) -> dict[str, Any]:
        info, full = self._snapshot(profile)
        if full is None:
            return {**info, "dates": [], "trigger_active_days": None, "trigger_active": None}
        info.update(dates=full["date"].dt.strftime("%Y-%m-%d").tolist(),
                    trigger_active_days=int(full["trigger_active"].sum()))
        if date is None:
            return info
        try:
            target = calendar_date.fromisoformat(date)
        except ValueError:
            return {**info, "date": date, "error": "invalid date"}
        prior = full[full["date"].dt.date <= target]
        if prior.empty:
            return {**info, "date": date, "risk_score": None, "severity": "NO_DATA",
                    "trigger_active": None, "consecutive_high_count": None,
                    "stations": [], "reservoirs": []}
        step = _row(prior.iloc[-1])
        return {**info, **step, "stations": self.ds.station_rows_for_date(step["date"]),
                "reservoirs": self.ds.reservoirs(date=step["date"], cutoff=cutoff)}
