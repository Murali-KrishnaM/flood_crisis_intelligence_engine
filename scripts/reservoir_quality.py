"""Source-clock reservoir chronology. No timezone conversion or unit inference."""
from __future__ import annotations

import re
from datetime import datetime, time

import pandas as pd

MEASUREMENTS = ("waterlevel", "storage", "inflow_total", "outflow_total")
CLOCK = re.compile(r"(\d{1,2}):([0-5]\d)(?::([0-5]\d))?\s*(AM|PM)?", re.ASCII | re.I)
CUTOFF = re.compile(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2})?)?", re.ASCII)


def parse_clock(label) -> time | None:
    match = CLOCK.fullmatch(str(label).strip())
    if not match:
        return None
    hour, minute, second, suffix = match.groups()
    hour = int(hour)
    if suffix:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if suffix.upper() == "PM" else 0)
    if hour > 23:
        return None
    return time(hour, int(minute), int(second or 0))


def parse_cutoff(value: str) -> datetime:
    """Inclusive end of a source calendar day, or a precise naive source time."""
    if not CUTOFF.fullmatch(value):
        raise ValueError("Expected YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS] without timezone")
    parsed = datetime.fromisoformat(value)
    return parsed if "T" in value else datetime.combine(parsed.date(), time.max)


def reservoir_observations(frame: pd.DataFrame) -> pd.DataFrame:
    """Preserve every version and source label. Group by actual parsed clock time."""
    out = frame.copy()
    for canonical, legacy in (("reservoir_id", "tankid"), ("observation_date", "date"),
                              ("observation_time", "time")):
        if canonical not in out:
            if legacy not in out and canonical != "observation_time":
                raise ValueError(f"Missing reservoir field {canonical}")
            out[canonical] = out.get(legacy, None)
    day = pd.to_datetime(out.observation_date, format="%Y-%m-%d", errors="coerce")
    clock = out.observation_time.map(parse_clock)
    seconds = clock.map(lambda t: t.hour * 3600 + t.minute * 60 + t.second if t else None)
    out["observation_timestamp"] = day + pd.to_timedelta(seconds.astype(float), unit="s")
    out["time_status"] = "parsed_source_clock"
    out.loc[clock.isna(), "time_status"] = "invalid_time"
    blank = out.observation_time.fillna("").astype(str).str.strip().eq("")
    out.loc[blank, "time_status"] = "missing_time"
    if "time" in frame and "observation_time" in frame:
        supplied = frame["time"].fillna("").astype(str).str.strip().ne("")
        disagree = supplied & frame["time"].map(parse_clock).ne(clock)
        out.loc[disagree, "time_status"] = "conflicting_time_labels"
        out.loc[disagree, "observation_timestamp"] = pd.NaT
    out.loc[day.isna(), "time_status"] = "invalid_date"

    for field in MEASUREMENTS:
        if field not in out:
            out[field] = None
        raw = field + "_raw"
        if raw not in out:
            out[raw] = out[field]
        out[field] = pd.to_numeric(out[field], errors="coerce").replace(
            [float("inf"), -float("inf")], float("nan"))

    keys = ["reservoir_id", "observation_timestamp"]
    valid = out.observation_timestamp.notna()
    grouped = out.loc[valid].groupby(keys, sort=False)
    # A missing value and a recorded measurement at the same instant also disagree.
    conflict = grouped[list(MEASUREMENTS)].transform("nunique", dropna=False).gt(1).any(axis=1)
    out["conflict"] = False
    out.loc[valid, "conflict"] = conflict
    if "record_status" in out:
        flagged = out.record_status.eq("conflicting_source_versions")
        out["conflict"] |= flagged.groupby([out[k] for k in keys], dropna=False).transform("any")
    # Exact source anomaly identified during the Phase I investigation.
    # This is a review marker for one record, never a physical plausibility bound.
    out["waterlevel_review"] = (out.reservoir_id.eq("Cho001")
                                & out.observation_timestamp.eq(pd.Timestamp("2023-04-07 06:00"))
                                & out.waterlevel.eq(1947.88174337092))
    out["quality_status"] = "observed"
    out.loc[out.waterlevel_review, "quality_status"] = "waterlevel_unverified"
    out.loc[out.conflict, "quality_status"] = "conflicting_source_versions"
    out.loc[~valid, "quality_status"] = out.loc[~valid, "time_status"]
    out.loc[out.reservoir_id.isin(["_meta", "meta"]), "quality_status"] = "metadata"
    return out.sort_values(["reservoir_id", "observation_timestamp"], kind="stable", na_position="last")
