"""Build an isolated, source-linked P0-B audit. No baseline artifacts are replaced."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from build_canonical_dataset import canonical_rainfall, canonical_reservoir, classify_days
from pipeline_common import write_csv
from rainfall_csv_processor import audit_rainfall, read_rainfall_csv
from rtff_arg_processor import compute_arg_quality, process_arg_directory
from rtff_reservoir_processor import compute_reservoir_quality, process_reservoir_directory
from source_provenance import inventory, local_digest


def _historical(root: Path, files: pd.DataFrame, output: Path) -> dict:
    candidates = files[files.role == "historical"]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one historical rainfall CSV")
    row = candidates.iloc[0]
    raw, encoding = read_rainfall_csv(root / row.source_file)
    result = audit_rainfall(raw, row.source_file, dict(
        source_sha256=row.local_sha256, encoding_used=encoding, source_size_bytes=int(row.local_bytes)))
    for name in ("rows", "analytical", "quality", "duplicate_report", "conflicts"):
        write_csv(result[name], output / f"historical_{name}.csv")
    values = result["quality"].set_index("metric")["value"]
    counts = {k: int(values[k]) for k in (
        "total_rows", "duplicate_full_rows", "duplicate_station_date_keys", "exact_duplicate_keys",
        "exact_duplicate_extra_rows", "conflicting_keys", "rows_in_conflicting_keys",
        "full_row_duplicates_inside_conflicting_keys", "eligible_station_dates", "excluded_source_rows")}
    if result["analytical"].duplicated(["station", "parsed_date"]).any():
        raise ValueError("Analytical historical keys are not unique")
    return counts


def _rainfall(root: Path, tiles: set[str], output: Path) -> dict:
    hours, days, issues, counts = process_arg_directory(
        root / "Datasets/raw/rtff/arg", root, tile_paths=tiles)
    canonical, stats = canonical_rainfall(hours, days)
    days = classify_days(days)
    negative = hours[hours.rainfall_quality.eq("negative_unresolved")]
    for name, frame in {
        "arg_hours": hours, "arg_days": days, "arg_issues": issues, "negative_hours": negative,
        "arg_quality": compute_arg_quality(days, issues, counts), "canonical_rainfall": canonical,
    }.items():
        write_csv(frame, output / f"{name}.csv")
    stats.update(distinct_negative_station_dates=len(negative.drop_duplicates(["station_id", "source_date"])),
                 null_hourly_values=int(hours.rainfall_quality.eq("null").sum()),
                 eligible_daily_measurements=int(days.analytical_daily_rainfall.notna().sum()),
                 negative_hours=len(negative),
                 negative_hours_by_station=negative.station_id.value_counts().to_dict(),
                 days_with_negative_hours=int(days.hour_negative.gt(0).sum()),
                 negative_daily_values=int(days.daily_quality.eq("negative_unresolved").sum()),
                 canonical_negative_hours=int(canonical.rainfall_value.lt(0).sum()),
                 source_issues=len(issues))
    return stats


def _reservoir(root: Path, tiles: set[str], output: Path) -> dict:
    rows, issues, counts = process_reservoir_directory(
        root / "Datasets/raw/rtff/reservoir", root, tile_paths=tiles)
    canonical, stats = canonical_reservoir(rows)
    conflicts = canonical[canonical.conflict]
    stats.update(conflict_groups=conflicts.groupby(["reservoir_id", "observation_timestamp"]).ngroups,
                 distinct_observation_times=canonical.groupby(["reservoir_id", "observation_timestamp"]).ngroups,
                 source_issues=len(issues))
    for name, frame in {
        "reservoir_source": rows, "reservoir_issues": issues,
        "reservoir_quality": compute_reservoir_quality(rows, issues, counts),
        "canonical_reservoir": canonical, "reservoir_conflicts": conflicts,
        "reservoir_review": canonical[canonical.quality_status.ne("observed")],
    }.items():
        write_csv(frame, output / f"{name}.csv")
    return stats


def run_integrity(root: Path, run_id: str, *, audit_parent: Path | None = None) -> dict:
    """Validate manifests before analysis. File discrepancies produce diagnostic reports."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run_id):
        raise ValueError("Run ID must contain only letters, digits, underscores or hyphens")
    output = (audit_parent or root / "Datasets" / "audits") / run_id
    if output.exists():
        raise FileExistsError(f"Audit already exists: {output}. Select a fresh --run-id.")
    sources, files = inventory(root)
    output.mkdir(parents=True, exist_ok=False)
    write_csv(sources, output / "sources.csv")
    write_csv(files, output / "files.csv")
    manifest = files[files.manifest_data_row.notna()]
    problems = files[~files.integrity_status.isin(["matched", "inventory_only", "unlisted_tile"])]
    report = {
        "schema_version": 1, "status": "degraded" if len(problems) else "complete",
        "audit_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "measurement_units": "unverified", "source_timezone": "unknown",
        "provenance": {
            "sources": len(sources), "file_references": len(files),
            "manifest_entries": len(manifest),
            "unlisted_tile_rows": int(files.loc[files.integrity_status.eq("unlisted_tile"), "local_rows"].sum()),
            "statuses": files.integrity_status.value_counts().to_dict(),
            "matched_by_source": manifest[manifest.integrity_status.eq("matched")].groupby(
                manifest.source_id.str.split(":").str[0]).size().to_dict(),
        },
    }
    if problems.empty:
        tiles = set(files.loc[files.role.eq("tile"), "source_file"])
        report["historical"] = _historical(root, files, output)
        report["rainfall"] = _rainfall(root, tiles, output)
        report["reservoir"] = _reservoir(root, tiles, output)
        for item in files.itertuples():
            if local_digest(root / item.source_file) != item.local_sha256:
                raise ValueError(f"Input changed during audit: {item.source_file}")
        if report["rainfall"]["source_issues"] or report["reservoir"]["source_issues"]:
            report["status"] = "degraded"
    report["output_sha256"] = {p.name: local_digest(p) for p in sorted(output.glob("*.csv"))}
    with (output / "quality.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, allow_nan=False, indent=2)
        stream.write("\n")
    return report
