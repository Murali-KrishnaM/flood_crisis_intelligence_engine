"""Reconcile complete RTFF records without assigning units or replacing daily values."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from research_evidence import ROOT, save_report, verify_sources
from rtff_arg_processor import ARG_HOUR_FIELDS
from source_provenance import local_digest

KEY = ["source_file", "source_record_index"]
TOLERANCE = 1e-6


def reconcile(days: pd.DataFrame, hours: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Compare like-for-like P0-B pointers. Incomplete rows never contribute partial sums."""
    kept = days.loc[days.keep].set_index(KEY, verify_integrity=True)
    if kept.duplicated(["station_id", "parsed_date"]).any():
        raise ValueError("Conflicting or repeated station-days require review")
    if (
        hours.duplicated([*KEY, "source_hour_label"]).any()
        or not hours.source_hour_label.isin(ARG_HOUR_FIELDS).all()
    ):
        raise ValueError("Repeated or unknown source slot")
    wide = hours.pivot(index=KEY, columns="source_hour_label", values="analytical_rainfall")
    if len(hours) != 24 * len(kept) or not wide.index.sort_values().equals(kept.index.sort_values()):
        raise ValueError("Expected 24 source slots for every retained daily record")
    wide = wide.reindex(kept.index)
    daily = kept.analytical_daily_rainfall
    if (
        (wide < 0).any().any()
        or (daily < 0).any()
        or np.isinf(wide).any().any()
        or np.isinf(daily).any()
    ):
        raise ValueError("Ineligible measurement in P0-B analytical columns")
    delta = (daily - wide.sum(axis=1, min_count=24)).where(kept.daily_quality.eq("ok"))
    mismatches = delta.abs() > TOLERANCE
    details = kept.loc[mismatches, ["station_id", "parsed_date"]].copy()
    details["difference"] = delta[mismatches]
    return details.reset_index(), {
        "version": "p0c-measurement-v1",
        "unit": "unknown",
        "interval": "unknown",
        "retained": len(kept),
        "comparable": int(delta.notna().sum()),
        "excluded": int(delta.isna().sum()),
        "absolute_tolerance": TOLERANCE,
        "different": len(details),
        "different_by_station": details.station_id.value_counts().to_dict(),
    }


def measure(audit: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    reference = json.loads((ROOT / "docs/p0b-quality.json").read_bytes())["output_sha256"]
    inputs = {}
    for filename in ("arg_days.csv", "canonical_rainfall.csv"):
        inputs[filename] = local_digest(audit / filename)
        if inputs[filename] != reference[filename]:
            raise ValueError(f"P0-B audit hash mismatch for {filename}")
    details, summary = reconcile(
        pd.read_csv(audit / "arg_days.csv", low_memory=False),
        pd.read_csv(audit / "canonical_rainfall.csv", low_memory=False),
    )
    status = verify_sources(ROOT / "Datasets/research/p0c")
    summary["source_integrity"] = {key: status[key] for key in ("R1", "R2")}
    summary["inputs"] = inputs
    details.to_csv(output / "arithmetic_differences.csv", index=False, mode="x")
    save_report(output / "measurements.json", summary)
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=ROOT / "Datasets/audits/p0b")
    parser.add_argument("--output", type=Path, required=True, help="fresh research directory")
    args = parser.parse_args(argv)
    try:
        summary = measure(args.audit, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))
    return int(any(v != "matched" for v in summary["source_integrity"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
