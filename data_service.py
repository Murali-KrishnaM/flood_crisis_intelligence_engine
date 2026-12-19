from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from scripts.rainfall_quality import daily_readings
from scripts.reservoir_quality import MEASUREMENTS, parse_cutoff, reservoir_observations

ACTIVE_STATIONS = [
    "Anna_University",
    "CHN_TARAMANI",
    "CHN13Z178WG",
    "ARG_NIOT_Pallikaranai",
]
ACTIVE_RESERVOIRS = ["RD001", "Cho001", "Po001", "TK-001", "TNCH-07-T0726"]
RESERVOIR_NAMES = {
    "RD001": "Red Hills",
    "Cho001": "Cholavaram",
    "Po001": "Poondi",
    "TK-001": "Thervoy Kandigal",
    "TNCH-07-T0726": "Chembarambakkam",
}


class DataService:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.processed = self.root / "Datasets" / "processed"
        self.metadata = self.root / "Datasets" / "metadata"
        self.raw = self.root / "Datasets" / "raw"
        self._cache = {}

    def _observations(self, name: str, transform) -> pd.DataFrame:
        """Cache the audited view, including source pointers, until the input changes."""
        path = self.processed / name
        try:
            stat = path.stat()
            version = (stat.st_mtime_ns, stat.st_size)
            if name not in self._cache or self._cache[name][0] != version:
                raw = pd.read_csv(path, dtype=str, keep_default_na=False)
                self._cache[name] = (version, transform(raw))
            return self._cache[name][1]
        except (OSError, ValueError) as exc:
            logging.getLogger(__name__).warning("Unavailable observation source %s: %s", name, exc)
            return pd.DataFrame()

    @staticmethod
    def _date_col(df: pd.DataFrame) -> str | None:
        for c in ("parsed_date", "date", "observation_date", "source_date"):
            if c in df.columns:
                return c
        return None

    @staticmethod
    def _rain_col(df: pd.DataFrame) -> str | None:
        for c in ("source_daily_rainfall_raw", "daily_rainfall", "rainfall_value", "Rainfall"):
            if c in df.columns:
                return c
        return None

    def _arg_days(self) -> pd.DataFrame:
        return self._observations("rtff_arg_day_records.csv", self._prepare_days)

    def _prepare_days(self, df: pd.DataFrame) -> pd.DataFrame:
        date_col, rain_col = self._date_col(df), self._rain_col(df)
        if not date_col or not rain_col or "station_id" not in df:
            raise ValueError("Missing station, date or daily rainfall")
        out = df[df.station_id.isin(ACTIVE_STATIONS)].copy()
        out["station"] = out.station_id
        fmt = "%d-%m-%Y" if date_col == "source_date" else "%Y-%m-%d"
        out["date"] = pd.to_datetime(out[date_col], format=fmt, errors="coerce")
        if out.date.isna().any():
            raise ValueError("Unparseable project station date")
        out = daily_readings(out, rain_col)
        if "hour_negative" in out:
            counts = pd.to_numeric(out.hour_negative, errors="coerce")
            out["hour_negative"] = counts.where(counts.between(0, 24) & counts.mod(1).eq(0))
        return out.sort_values(["date", "station_id"], kind="stable")

    @staticmethod
    def _sources(group: pd.DataFrame) -> list[dict]:
        fields = [k for k in ("source_file", "source_record_index") if k in group]
        return group[fields].to_dict("records") if fields else []

    def station_rows_for_date(self, date: str | None = None) -> list[dict[str, Any]]:
        df = self._arg_days()
        if df.empty:
            return []
        if date:
            target = pd.to_datetime(date, errors="coerce")
            if pd.isna(target):
                return []
            use = df[df["date"] <= target]
        else:
            use = df
        latest_date = use["date"].max() if not use.empty else None
        if latest_date is None:
            return []
        latest = use[use["date"] == latest_date]
        rows: list[dict[str, Any]] = []
        for station in ACTIVE_STATIONS:
            r = latest[latest["station_id"] == station]
            if r.empty:
                rows.append({"station_id": station, "station_name": self._station_name(station), "date": None, "rainfall_value": None, "available": False})
            else:
                reading = r.iloc[0]
                val = reading.rainfall_value
                conflict = reading.exclusion_reason == "conflicting_source_versions"
                negative_hours = reading.get("hour_negative")
                rows.append({
                    "station_id": station,
                    "station_name": self._station_name(station),
                    "date": latest_date.strftime("%Y-%m-%d"),
                    "rainfall_value": None if pd.isna(val) else float(val),
                    "available": not pd.isna(val),
                    "rainfall_raw": None if conflict else reading.rainfall_raw,
                    "exclusion_reason": reading.exclusion_reason,
                    "sources": self._sources(r),
                    "source_values": r.rainfall_raw.tolist(),
                    "negative_hour_count": None if conflict or pd.isna(negative_hours) else int(negative_hours),
                })
        return rows

    def _station_name(self, station_id: str) -> str:
        mapping = {
            "Anna_University": "Anna University",
            "CHN_TARAMANI": "Taramani",
            "CHN13Z178WG": "Velachery W178",
            "ARG_NIOT_Pallikaranai": "NIOT Pallikaranai",
        }
        return mapping.get(station_id, station_id)

    def rainfall_series(self, days: int = 30) -> dict[str, Any]:
        df = self._arg_days()
        if df.empty:
            return {"dates": [], "values": [], "available_counts": [], "station_count": 0, "source": "RTFF-derived processed data"}
        # All versions of a conflict are already masked. Keep even all-missing dates.
        unique = df.drop_duplicates(["date", "station_id"])
        panel = unique.pivot(index="date", columns="station_id", values="rainfall_value")
        panel = panel.reindex(columns=ACTIVE_STATIONS)
        panel["available_count"] = panel.notna().sum(axis=1)
        panel["aggregate"] = panel[ACTIVE_STATIONS].mean(axis=1, skipna=True)
        panel = panel.tail(days)
        return {
            "dates": [d.strftime("%Y-%m-%d") for d in panel.index],
            "values": [None if pd.isna(v) else float(v) for v in panel["aggregate"]],
            "station_count": len(ACTIVE_STATIONS),
            "available_counts": panel["available_count"].tolist(),
            "source": "RTFF-derived processed data",
        }

    def _reservoir_df(self) -> pd.DataFrame:
        return self._observations("canonical_reservoir.csv", self._prepare_reservoirs)

    @staticmethod
    def _prepare_reservoirs(df: pd.DataFrame) -> pd.DataFrame:
        out = reservoir_observations(df)
        return out[out.reservoir_id.isin(ACTIVE_RESERVOIRS)]

    def reservoirs(self, date: str | None = None, *, cutoff: str | None = None) -> list[dict[str, Any]]:
        limit = min((parse_cutoff(v) for v in (date, cutoff) if v is not None), default=None)
        df = self._reservoir_df()
        if df.empty:
            return []
        df = df[df.observation_timestamp.notna()]
        if limit is not None:
            df = df[df.observation_timestamp <= limit]
        rows = []
        for rid in ACTIVE_RESERVOIRS:
            group = df[df.reservoir_id == rid]
            if group.empty:
                continue
            stamp = group.observation_timestamp.max()
            versions = group[group.observation_timestamp == stamp]
            record = versions.iloc[0]
            conflict = bool(versions.conflict.any())
            review = bool(versions.waterlevel_review.any())
            labels = versions.observation_time.unique().tolist()
            rows.append({
                "reservoir_id": rid,
                "name": RESERVOIR_NAMES[rid],
                "date": stamp.date().isoformat(),
                "time": labels[0] if len(labels) == 1 else None,
                "time_labels": labels,
                "observation_timestamp": stamp.isoformat(),
                "timezone": None,
                "quality_status": record.quality_status,
                "sources": self._sources(versions),
                "version_count": len(versions),
                "conflicts_through_cutoff": int(group.loc[group.conflict, "observation_timestamp"].nunique()),
                "waterlevel_review": review,
                "waterlevel_raw": None if conflict or pd.isna(record.waterlevel_raw) else record.waterlevel_raw or None,
                **{field: None if conflict or (review and field == "waterlevel") else self._num(record[field])
                   for field in MEASUREMENTS},
            })
        return rows

    @staticmethod
    def _num(v: Any) -> float | None:
        return None if pd.isna(v) else float(v)

    def summary(self) -> dict[str, Any]:
        arg = self._arg_days()
        res = self._reservoir_df()
        return {
            "study_area": "Ward 177 / Velachery, Chennai",
            "rainfall_stations": [self._station_name(x) for x in ACTIVE_STATIONS],
            "station_count": len(ACTIVE_STATIONS),
            "rainfall_rows": len(arg),
            "rainfall_first_date": None if arg.empty else arg["date"].min().strftime("%Y-%m-%d"),
            "rainfall_last_date": None if arg.empty else arg["date"].max().strftime("%Y-%m-%d"),
            "reservoir_count": int(res["reservoir_id"].nunique()) if not res.empty else 0,
            "reservoir_rows": len(res),
            "reservoir_invalid_timestamps": int(res.observation_timestamp.isna().sum()) if not res.empty else 0,
            "reservoir_conflict_rows": int(res.conflict.sum()) if not res.empty else 0,
            "reservoir_waterlevel_reviews": int(res.waterlevel_review.sum()) if not res.empty else 0,
            "rainfall_excluded_rows": int(arg.rainfall_value.isna().sum()) if not arg.empty else 0,
        }

    def system_status(self, *, trigger_available: bool = False, policy: dict | None = None) -> dict[str, Any]:
        model = (self.processed / "model_predictions.csv").exists()
        if policy is None:
            policy = {
                "corpus_state": "READY" if any((self.root / "knowledge_base").rglob("*.pdf")) else "PENDING",
                "retrieval_state": "PENDING",
            }
        return {
            "stages": [
                {"name": "Data ingestion", "state": "ONLINE" if model else "DEGRADED"},
                {"name": "Risk model", "state": "ONLINE" if model else "PENDING"},
                {"name": "Persistence trigger", "state": "ONLINE" if trigger_available else "DEGRADED"},
                {"name": "Policy corpus", "state": policy["corpus_state"]},
                {"name": "Policy search", "state": policy["retrieval_state"]},
                {"name": "Local LLM", "state": policy.get("llm_state", "PENDING")},
                {"name": "Quote checks", "state": policy.get("verification_state", "PENDING")},
            ]
        }


__all__ = ["ACTIVE_RESERVOIRS", "ACTIVE_STATIONS", "DataService"]
