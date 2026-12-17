"""Shared measurement policy for source audits, models and the local service."""
from __future__ import annotations

import pandas as pd

if __package__:
    from .pipeline_common import to_float
else:
    from pipeline_common import to_float


def rainfall_reading(raw) -> tuple[float | None, str]:
    """Keep the observed number, even when it cannot be used in analysis."""
    if raw is pd.NA or raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None, "null"
    value, status = to_float(raw)
    if value is not None and value < 0:
        return value, "negative_unresolved"
    return value, status


def rainfall_columns(raw: pd.Series) -> pd.DataFrame:
    """Separate original values and quality from the aggregation input."""
    result = pd.DataFrame([rainfall_reading(x) for x in raw], index=raw.index,
                          columns=["observed_rainfall", "rainfall_quality"])
    result["observed_rainfall"] = result["observed_rainfall"].astype(float)
    result["exclusion_reason"] = result.rainfall_quality.replace({"ok": ""})
    result["analytical_rainfall"] = result.observed_rainfall.where(result.exclusion_reason.eq(""))
    return result


def daily_readings(frame: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Classify station/date versions before masking questionable measurements."""
    out = frame.copy()
    out["rainfall_raw"] = frame[value_col]
    quality = rainfall_columns(frame[value_col])
    out[quality.columns] = quality
    keys = ["station", "date"]
    # Unparseable and missing forms cannot be assumed equal to a measured zero.
    version = out.observed_rainfall.astype(object).where(
        out.observed_rainfall.notna(), out.rainfall_raw.astype("string").fillna(""))
    out["_version"] = version
    grouped = out.groupby(keys, dropna=False)
    conflicts = grouped["_version"].transform("nunique").gt(1)
    if "source_record_signature" in out:
        conflicts |= grouped["source_record_signature"].transform("nunique").gt(1)
    out["version_count"] = grouped["_version"].transform("size")
    out.loc[conflicts, "exclusion_reason"] = "conflicting_source_versions"
    out.loc[out.exclusion_reason.ne(""), "analytical_rainfall"] = float("nan")
    out["rainfall_value"] = out.analytical_rainfall
    return out.drop(columns="_version")


def historical_analysis(rows: pd.DataFrame) -> pd.DataFrame:
    """Add audit dispositions in place and return a separate, lineage-bearing view."""
    quality = rainfall_columns(rows.rainfall_raw)
    rows["rainfall_quality"] = quality.rainfall_quality
    reason = quality.exclusion_reason.copy()
    reason.loc[rows.exact_duplicate_later_copy] = "exact_duplicate_copy"
    keys = ["station", "parsed_date"]
    # Numeric equality alone does not establish identical source text.
    nonidentical = rows.record_status.eq("exact_duplicate_first_kept") & (
        rows.exact_duplicate_later_copy & ~rows.full_row_duplicate_later_copy)
    if nonidentical.any():
        differing = pd.MultiIndex.from_frame(rows.loc[nonidentical, keys])
        reason.loc[pd.MultiIndex.from_frame(rows[keys]).isin(differing)] = "nonidentical_source_text"
    reason.loc[rows.record_status.eq("conflicting_source_versions")] = "conflicting_source_versions"
    reason.loc[rows.parsed_date.isna() | rows.station.fillna("").str.strip().eq("")] = "missing_key"
    rows["exclusion_reason"] = reason
    rows["analytical_eligible"] = reason.eq("")
    selected = rows.loc[rows.analytical_eligible,
                        ["source_file", "district", "station", "parsed_date", "rainfall_value"]]
    lineage = (rows.groupby(keys, sort=False)["source_data_row"]
               .agg(lambda group: "|".join(map(str, group))).rename("source_data_rows"))
    return selected.join(lineage, on=keys, validate="one_to_one").reset_index(drop=True)
