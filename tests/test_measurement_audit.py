"""Arithmetic consistency is never a unit, time or conversion rule."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from measurement_audit import measure, reconcile
from rtff_arg_processor import ARG_HOUR_FIELDS


def sample():
    days, hours = [], []
    for n in range(4):
        day = {
            "source_file": "Test",
            "source_record_index": n,
            "station_id": "A",
            "parsed_date": f"2023-01-0{n + 1}",
            "keep": True,
            "daily_quality": "ok",
            "analytical_daily_rainfall": [24, 25, 23, 12][n],
        }
        days.append(day)
        for i, label in enumerate(ARG_HOUR_FIELDS):
            hours.append(
                {
                    "source_file": "Test",
                    "source_record_index": n,
                    "source_hour_label": label,
                    "analytical_rainfall": (None if i == 0 and n == 2 else 1),
                }
            )
    days[3].update(daily_quality="negative_unresolved", analytical_daily_rainfall=None)
    return pd.DataFrame(days), pd.DataFrame(hours)


def test_only_complete_nonnegative_pairs_can_be_compared():
    days, hours = sample()
    details, summary = reconcile(days, hours)
    assert (summary["comparable"], summary["different"], summary["excluded"]) == (2, 1, 2)
    assert details.source_record_index.tolist() == [1]
    assert details.iloc[0].difference == 1
    assert summary["unit"] == summary["interval"] == "unknown"


def test_duplicated_missing_and_replaced_slots_stop_the_check():
    days, hours = sample()
    for malformed in (
        hours.iloc[1:],
        pd.concat([hours, hours.iloc[:1]]),
        hours.replace({"h09_30": "h09_00"}),
    ):
        with pytest.raises(ValueError, match="slot"):
            reconcile(days, malformed)


def test_changed_audit_is_not_evidence(tmp_path):
    (tmp_path / "canonical_rainfall.csv").write_bytes(b"changed")
    (tmp_path / "arg_days.csv").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash"):
        measure(tmp_path, tmp_path / "results")


def test_source_registry_scope_and_rights():
    register = json.loads((ROOT / "docs/p0c/sources.json").read_bytes())
    sources = register["sources"]
    assert len({source["id"] for source in sources}) == len(sources)
    assert register["license"] == "UNKNOWN"
    for record in sources:
        assert record["retrieved_on"] <= register["checked_on"]
        assert record["bytes"] > 0 and len(record["sha256"]) == 64
        assert record["url"].startswith("https://")
