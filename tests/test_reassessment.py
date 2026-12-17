"""End-to-end on authorized local Phase I inputs, with all output isolated."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import reassessment as audit
from risk_profiles import DEMO, LEGACY
from source_provenance import local_digest


def test_changed_evidence_refused_before_scoring(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("a\n0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="baseline"):
        audit.check_digest(tmp_path, "a.csv", {"a.csv": {"sha256": "0" * 64}})


def test_reassessment_real_inputs(tmp_path):
    out = tmp_path / "new"
    report = audit.run(out)
    assert len(report["folds"]) == 7
    scores = pd.read_csv(out / "predictions.csv")
    assert scores.shape[0] == scores.target_date.nunique() == 600
    assert scores.target_date.is_monotonic_increasing
    assert scores.target_date.min() == "2023-04-01"
    assert scores.target_date.max() == "2024-11-20"
    assert scores.y_true.sum() == 79
    dev = report["development"]
    assert set(dev["by_fold"]) == set(scores.fold)
    for section in ("by_fold", "by_station_count", "by_composition", "by_season"):
        assert sum(row["xgboost"]["n"] for row in dev[section].values()) == 600
    base = dev["pooled"]["xgboost"]
    assert base["positives"] == 79 and sum(b["n"] for b in base["calibration"]) == 600
    assert report["sensitivity"]["available"]["classifier"] == base
    assert len(report["sensitivity"]) == 21
    network = report["sensitivity"]["outage:network"]
    assert network["classifier"]["unscored"] == 98
    assert network["classifier"]["n"] == network["matched_baseline"]["n"] == 502
    old = report["benchmark"]
    trigger = old["persistence"][DEMO]
    assert (trigger["rows"], trigger["positive_days"], trigger["qualifying_days"]) == (171, 11, 3)
    assert trigger["longest_streak"] == 1 and trigger["active_days"] == 0
    assert old["persistence"][LEGACY]["active_days"] == 0
    assert old["pooled"]["xgboost"]["confusion"] == [[124, 36], [7, 4]]
    assert old["pooled"]["xgboost"]["average_precision"] == pytest.approx(0.2455128454)
    assert old["pooled"]["xgboost"]["roc_auc"] == pytest.approx(0.7224431818)
    for name, digest in report["outputs"].items():
        assert local_digest(out / name) == digest
    tables = pd.read_csv(out / "classifier.csv")
    pooled = tables[(tables.scope == "development") & (tables.group == "pooled")]
    assert pooled.set_index("model").loc["xgboost", "brier"] == pytest.approx(base["brier"])
    assert "date" not in tables and len(pooled) == 3
    assert len(pd.read_csv(out / "station_sensitivity.csv")) == 21
    assert len(pd.read_csv(out / "persistence.csv")) == 2 * (7 + 2)
    assert json.loads((out / "protocol.json").read_bytes())["inputs"] == report["inputs"]
    payload = (out / "evaluation.json").read_text(encoding="utf-8")
    assert str(ROOT) not in payload and "NaN" not in payload
    assert json.loads(payload)["development"] == dev
    with pytest.raises(FileExistsError):
        audit.run(out)
