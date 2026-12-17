"""A regeneration run is isolated and completed only after historical comparisons."""

import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import regenerate as regen


@pytest.mark.parametrize("name", ["../escape", "", "a/b", r"a\b", ".hidden", "CON", "name:stream"])
def test_unsafe_run_id(name, tmp_path):
    with pytest.raises(ValueError):
        regen.regenerate(name, "replay", parent=tmp_path)
    assert not list(tmp_path.iterdir())


def test_failure_has_no_success_marker_and_cannot_replace_prior_run(tmp_path, monkeypatch):
    def fail(*args):
        raise ValueError("comparison failed")

    monkeypatch.setattr(regen, "replay", fail)
    with pytest.raises(ValueError, match="comparison failed"):
        regen.regenerate("incomplete", "replay", parent=tmp_path)
    assert not (tmp_path / "incomplete" / "complete.json").exists()
    with pytest.raises(FileExistsError):
        regen.regenerate("incomplete", "replay", parent=tmp_path)


def test_audit_comparison_checks_more_than_summary_counts(tmp_path):
    expected = regen.read_object(ROOT / "docs/p0b-quality.json")
    csv = tmp_path / "historical_quality.csv"
    csv.write_bytes(b"section,metric,value,note\r\nprovenance,audit_utc,2026-12-17T00:00:00+00:00,\r\n")
    actual = deepcopy(expected)
    actual["output_sha256"][csv.name] = regen.sha256(csv)
    with pytest.raises(ValueError, match="historical_quality"):
        regen.compare_quality(tmp_path, actual, expected)


def test_complete_regeneration(tmp_path, monkeypatch):
    monkeypatch.setenv("CIE_TRIGGER_PROFILE", "bogus")
    report = regen.regenerate("repeat", "all", parent=tmp_path)
    output = tmp_path / "repeat"
    assert json.loads((output / "complete.json").read_bytes()) == report
    assert report["audit"]["tables"] == 19
    assert report["replay"]["feature_rows"] == 1136
    assert report["replay"]["score_rows"] == 1135
    assert report["replay"]["max_abs_error"] < 1e-7
    assert sorted(report["replay"]["replay_rows"].values()) == [20, 92]
    assert report["research"]["tables"] == 9
    assert all(regen.sha256(output / name) == digest for name, digest in report["outputs"].items())
    for name in ["Datasets/processed/model_features.csv", "Datasets/processed/risk_trigger_history.csv"]:
        assert name not in report["inputs"]
    with pytest.raises(FileExistsError):
        regen.regenerate("repeat", "all", parent=tmp_path)


def test_checked_in_comparison_tables_match_protocol_bytes():
    protocol = regen.read_object(ROOT / "docs/p0c/protocol.json")
    for name in ("calibration.csv", "classifier.csv", "persistence.csv", "station_sensitivity.csv"):
        assert regen.sha256(ROOT / "docs/p0c" / name) == protocol["outputs"][name]
