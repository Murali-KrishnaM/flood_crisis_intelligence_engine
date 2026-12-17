"""Profile selection and Phase I historical evidence. No network access."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

import app
from data_service import DataService
from risk_engine import RiskEngine
from scripts import risk_trigger as trigger

ROOT = Path(__file__).resolve().parents[1]
DEMO = "phase1_demo_v1"
LEGACY = "legacy_trigger_v1"
ARCHIVE = ROOT / "Datasets/metadata/trigger_config.json"


@pytest.fixture(autouse=True)
def clear_profile(monkeypatch):
    monkeypatch.delenv("CIE_TRIGGER_PROFILE", raising=False)


@pytest.mark.parametrize("content", [None, "{", "{}", "null", '{"high_threshold":0.1}'])
def test_degraded_configuration(tmp_path, content, monkeypatch):
    service = DataService(tmp_path)
    service.metadata.mkdir(parents=True)
    if content is not None:
        (service.metadata / ARCHIVE.name).write_text(content)
    monkeypatch.setattr(app, "risk", RiskEngine(service))
    client = app.app.test_client()
    for route in ["risk-config", "current-risk", "risk-history", "replay?date=2024-10-13"]:
        data = client.get("/api/" + route).get_json()
        assert data["status"] == "degraded" and data["error"]
        assert data["config"] is None and data.get("trigger_active") is None
    assert client.get("/api/system-status").get_json()["stages"][2]["state"] == "DEGRADED"


def test_partial_config_cannot_mix_profiles(tmp_path):
    path = tmp_path / "partial.json"
    path.write_text('{"high_threshold":0.1}')
    with pytest.raises(ValueError):
        trigger.load_trigger_config(path)


def test_no_overwrite(tmp_path):
    path = tmp_path / "archived.json"
    path.write_text("evidence")
    with pytest.raises(FileExistsError):
        trigger.write_trigger_config(trigger.TriggerConfig(), path)
    assert path.read_text() == "evidence"


def test_preservation():
    manifest = json.loads((ROOT / "docs/baseline-03515bd.json").read_text())
    for name, record in manifest["artifacts"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == record["sha256"], name
@pytest.mark.parametrize("profile,start,end", [
    (DEMO, "2022-11-01", "2022-11-20"),
    (LEGACY, "2024-10-01", "2024-12-31"),
])
def test_golden_replays(profile, start, end, tmp_path):
    from scripts import replay_risk

    original = ROOT / f"artifacts/replay/risk_replay_{start}_{end}.csv"
    path = tmp_path / "replay.csv"
    args = ["--start", start, "--end", end, "--with-trigger", "--profile", profile, "--output", str(path)]
    assert replay_risk.main(args) == 0
    actual = pd.read_csv(path)
    pd.testing.assert_frame_equal(actual, pd.read_csv(original), check_exact=True)
    meta = json.loads(path.with_suffix(".csv.json").read_text())
    audit = json.loads((ROOT / "docs/replay-interpretations.json").read_text())
    record = audit["exports"][original.relative_to(ROOT).as_posix()]
    assert meta == record["reproduction"]
    assert meta["history_sha256"] == record["original_sha256"]
    cfg = meta["effective_config"]
    assert cfg["profile_id"] == profile
    assert cfg["inference"]["profile_id"] == "model_inference_v1"
    assert meta["dataset_sha256"] == trigger.profiles.sha256(ROOT / "Datasets/processed/rtff_arg_day_records.csv")
    assert meta["history_sha256"] == trigger.profiles.sha256(path)
    assert cfg["inference"]["model_sha256"] == trigger.profiles.sha256(ROOT / "models/xgboost_model.json")
    assert replay_risk.main(args) == 1
    assert trigger.profiles.sha256(path) == meta["history_sha256"]

    history = tmp_path / "history.csv"
    assert trigger.main(["--profile", profile, "--history-out", str(history)]) == 0
    assert json.loads(history.with_suffix(".csv.json").read_text())["effective_config"] == cfg
    full = pd.read_csv(history)
    if profile == DEMO:
        archived = pd.read_csv(ROOT / "Datasets/processed/risk_trigger_history.csv")
        pd.testing.assert_frame_equal(full, archived, check_exact=True)
    selected = full.set_index("date").loc[start:end]
    assert selected.risk_score.round(4).tolist() == actual.risk_score.tolist()
    assert selected.severity.tolist() == actual.trigger_severity.tolist()
    for key in ["consecutive_high_count", "trigger_active", "trigger_reason"]:
        assert selected[key].tolist() == actual[key].tolist()

    client = app.app.test_client()
    for route in ["risk-config", "current-risk", "risk-history", "replay"]:
        assert client.get(f"/api/{route}?profile={profile}").json["config"] == cfg
    data = client.get(f"/api/risk-history?days=2000&profile={profile}").json
    assert data["dates"] == full.date.tolist()
    assert data["trigger_active"] == full.trigger_active.tolist()
    assert data["severities"] == full.severity.tolist()
    assert data["scores"] == full.risk_score.tolist()


@pytest.mark.parametrize("day,score,severity,count", [
    ("2024-10-13", 0.15487061, "HIGH", 3),
    ("2024-10-20", 0.15020107, "HIGH", 3),
    ("2024-10-21", 0.18032351, "CRITICAL", 4),
])
def test_disputed_dates(day, score, severity, count):
    client = app.app.test_client()
    for profile in (DEMO, LEGACY):
        data = client.get(f"/api/replay?date={day}&profile={profile}").json
        assert data["risk_score"] == score
        assert data["severity"] == (severity if profile == DEMO else "BELOW_HIGH")
        assert data["consecutive_high_count"] == (count if profile == DEMO else 0)
        assert data["trigger_active"] is (profile == DEMO)


def test_precedence(monkeypatch, tmp_path):
    select = trigger.profiles.select
    assert select().profile_id == DEMO
    monkeypatch.setenv("CIE_TRIGGER_PROFILE", LEGACY)
    assert select().profile_id == LEGACY
    assert select(DEMO).profile_id == DEMO
    assert select(config_path=ARCHIVE).profile_id == DEMO
    with pytest.raises(ValueError):
        select(LEGACY, config_path=ARCHIVE)
    with pytest.raises(FileNotFoundError):
        select(config_path=tmp_path / "absent.json")
    monkeypatch.setenv("CIE_TRIGGER_PROFILE", "model_inference_v1")
    with pytest.raises(ValueError):
        select()
    assert app.app.test_client().get("/api/current-risk").json["status"] == "degraded"
    assert select(DEMO).profile_id == DEMO


@pytest.mark.parametrize("key,value", [
    ("max_gap_days", False), ("persistence_days", 0), ("trigger_threshold", 1.1),
    ("high_threshold", 0.21), ("critical_threshold", None), ("score_column", "p_logreg"),
    ("persistence_days", 1.5), ("trigger_threshold", 0.11), ("unknown", 42),
])
def test_invalid_settings(tmp_path, key, value):
    path = tmp_path / "settings.json"
    data = json.loads(ARCHIVE.read_text())
    data[key] = value
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        trigger.profiles.select(config_path=path)
    assert trigger.main(["--trigger-config", str(path), "--replay"]) == 1


@pytest.mark.parametrize("profile", [DEMO, LEGACY])
def test_inclusive_boundaries_and_precision(profile, tmp_path):
    import math
    cfg = trigger.profiles.select(profile).config
    for value, level in [(cfg.high_threshold, "HIGH"), (cfg.critical_threshold, "CRITICAL")]:
        assert trigger.severity_from_score(value, cfg) == level
        assert trigger.severity_from_score(math.nextafter(value, 0), cfg) != level
    v = cfg.trigger_threshold
    scores = [v, v, math.nextafter(v, 0), v, v, v]
    path = tmp_path / "predictions.csv"
    pd.DataFrame({"date": pd.date_range("2024-01-01", periods=6), "p_xgboost": scores}).to_csv(path, index=False)
    full = trigger.replay_with_trigger(path, config=cfg)
    assert full.consecutive_high_count.tolist() == [1, 2, 0, 1, 2, 3]
    tail = trigger.replay_with_trigger(path, start="2024-01-06", config=cfg)
    pd.testing.assert_frame_equal(tail, full.tail(1).reset_index(drop=True))


def test_inference_metadata_drift(tmp_path):
    data = json.loads((ROOT / "models/model_metadata.json").read_text())
    del data["xgboost_decision_threshold"]
    (tmp_path / "model_metadata.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="model_inference_v1"):
        trigger.profiles.select(DEMO, model_dir=tmp_path)
def test_sidecar_reuse_requires_consistency(tmp_path):
    history = tmp_path / "history.csv"
    sidecar = history.with_suffix(".csv.json")
    assert trigger.main(["--history-out", str(history)]) == 0
    assert trigger.profiles.select(config_path=sidecar).profile_id == DEMO
    data = json.loads(sidecar.read_text())
    data["effective_config"]["inference"]["classification_threshold"] = 0.4
    sidecar.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        trigger.profiles.select(config_path=sidecar)


def test_duplicate_config_keys(tmp_path):
    path = tmp_path / "duplicate.json"
    path.write_text('{"high_threshold":0.7,' + ARCHIVE.read_text().split("{", 1)[1])
    with pytest.raises(ValueError, match="Duplicate"):
        trigger.profiles.select(config_path=path)


def test_missing_predictions_does_not_serve_stale_history(tmp_path):
    service = DataService(tmp_path)
    service.processed.mkdir(parents=True)
    (service.processed / "risk_trigger_history.csv").write_text("date,risk_score\n2024-10-13,0.8\n")
    response = RiskEngine(service).current_risk(DEMO)
    assert response["status"] == "degraded"
    assert response["trigger_active"] is None and response["risk_score"] is None


def test_external_default_is_reported_and_overridable(tmp_path, capsys):
    path = tmp_path / "custom.csv"
    path.write_text("date,p_xgboost\n2024-10-01,0.16\n")
    args = ["--predictions", str(path), "--replay"]
    assert trigger.main(args) == 0
    assert LEGACY in capsys.readouterr().out
    assert trigger.main(args + ["--profile", DEMO]) == 0
    assert DEMO in capsys.readouterr().out


def test_no_silent_inference_fallback():
    from scripts import replay_risk

    bundle = {"metadata": {}, "feature_columns": []}
    with pytest.raises(ValueError, match="severity"):
        replay_risk.predict_risk_frame(pd.DataFrame(), bundle)


def test_inference_only_export(tmp_path):
    from scripts import replay_risk

    path = tmp_path / "model.csv"
    args = ["--start", "2024-10-13", "--end", "2024-10-13", "--output", str(path)]
    assert replay_risk.main(args + ["--profile", DEMO]) == 1
    assert not path.exists()
    assert replay_risk.main(args) == 0
    row = pd.read_csv(path).iloc[0]
    assert row.severity == "LOW" and not row.trigger_candidate and "trigger_active" not in row
    cfg = json.loads(path.with_suffix(".csv.json").read_text())["effective_config"]
    assert set(cfg) == {"inference"} and cfg["inference"]["classification_threshold"] == 0.10


def test_model_replay_carries_pre_window_streak(tmp_path):
    from scripts import replay_risk

    path = tmp_path / "slice.csv"
    assert replay_risk.main(["--with-trigger", "--start", "2024-10-21", "--end", "2024-10-21",
                             "--output", str(path)]) == 0
    row = pd.read_csv(path).iloc[0]
    assert row.consecutive_high_count == 4 and row.trigger_active
    assert row.trigger_severity == "CRITICAL" and row.severity == "LOW"
    assert row.risk_score == 0.1803


@pytest.mark.parametrize("flag", ["--trigger-threshold", "--severity-thresholds"])
def test_unversioned_replay_overrides_rejected(flag):
    from scripts import replay_risk

    with pytest.raises(SystemExit) as error:
        replay_risk.parse_args(["--start", "2024-10-13", "--end", "2024-10-13", flag, "0.1"])
    assert error.value.code == 2
