"""Versioned Phase I interpretations. No fitting or threshold selection."""
from __future__ import annotations

import hashlib
import json
import numbers
import os
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT_CONFIG = ROOT / "Datasets" / "metadata" / "trigger_config.json"
SCORE_COLUMN = "p_xgboost"


def _is_number(x: Any) -> bool:
    return isinstance(x, numbers.Real) and not isinstance(x, bool)


@dataclass(frozen=True)
class TriggerConfig:
    """Internal, configurable thresholds. Scores are model probabilities in [0, 1]."""

    high_threshold: float = 0.70
    critical_threshold: float = 0.85
    trigger_threshold: float = 0.70
    persistence_days: int = 3
    max_gap_days: int = 1

    def __post_init__(self) -> None:
        for name in ("high_threshold", "critical_threshold", "trigger_threshold"):
            v = getattr(self, name)
            if not _is_number(v) or not 0.0 <= v <= 1.0:
                raise ValueError(f"{name} must be a number in [0, 1], got {v!r}")
        if self.high_threshold > self.critical_threshold:
            raise ValueError("high_threshold must not exceed critical_threshold")
        for name in ("persistence_days", "max_gap_days"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise ValueError(f"{name} must be an integer >= 1, got {v!r}")


DEMO = "phase1_demo_v1"
LEGACY = "legacy_trigger_v1"
PROFILES = {
    DEMO: TriggerConfig(high_threshold=0.10, critical_threshold=0.18, trigger_threshold=0.15),
    LEGACY: TriggerConfig(),
}
RATIONALE = {
    DEMO: "Reproduces Phase I trigger history and November 2022 demo. Unvalidated.",
    LEGACY: "Original trigger defaults reproduce the October–December 2024 export. Unvalidated.",
}
INFERENCE = {
    "profile_id": "model_inference_v1",
    "version": 1,
    "classification_threshold": 0.10,
    "severity_thresholds": {"MODERATE": 0.30, "HIGH": 0.60},
    "trigger_candidate_threshold": 0.60,
    "justification": "Recorded XGBoost decision, severity and single-day candidate settings.",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate configuration key: {key}")
        obj[key] = value
    return obj


def _invalid_constant(value):
    raise ValueError(f"Non-finite configuration value: {value}")


def read_object(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object,
                      parse_constant=_invalid_constant)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object in {path.name}")
    return data


def load_trigger_config(path: Path | str | None = None, *,
                        model_dir: Path = ROOT / "models") -> TriggerConfig:
    """None explicitly requests the historical low-level library default."""
    if path is None:
        return PROFILES[LEGACY]
    data = read_object(Path(path))
    required = {f.name for f in fields(TriggerConfig)} | {"score_column"}
    optional = {"severity_labels", "persistence_rule", "notice", "effective_config",
                "dataset_sha256", "history_sha256", "prediction_source"}
    if required - data.keys() or data.keys() - required - optional:
        raise ValueError("Incomplete or unknown trigger configuration fields")
    if data["score_column"] != SCORE_COLUMN:
        raise ValueError(f"Expected score_column={SCORE_COLUMN}")
    if "severity_labels" in data and data["severity_labels"] != ["BELOW_HIGH", "HIGH", "CRITICAL", "NO_DATA"]:
        raise ValueError("Unexpected trigger severity labels")
    for key in ("notice", "persistence_rule"):
        if key in data and (not isinstance(data[key], str) or not data[key].strip()):
            raise ValueError(f"Invalid {key}")
    for key in ("history_sha256", "dataset_sha256"):
        if key in data and not re.fullmatch("[a-f0-9]{64}", str(data[key])):
            raise ValueError(f"Invalid {key}")
    config = TriggerConfig(**{f.name: data[f.name] for f in fields(TriggerConfig)})
    if "effective_config" not in data and {"dataset_sha256", "history_sha256", "prediction_source"} & data.keys():
        raise ValueError("Missing effective configuration for history export")
    if "effective_config" in data:
        effective = data["effective_config"]
        if not isinstance(effective, dict) or not isinstance(effective.get("profile_id"), str):
            raise ValueError("Invalid effective profile")
        profile = effective["profile_id"]
        if profile not in PROFILES or config != PROFILES[profile]:
            raise ValueError("Invalid effective profile")
        source = effective.get("source")
        if source not in ("explicit", "CIE_TRIGGER_PROFILE", "project trigger_config.json",
                          "external predictions compatibility default"):
            raise ValueError("Unknown profile selection source")
        expected = Selection(profile, source, inference_profile(model_dir)).describe()
        if json.dumps(effective, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError("Recorded configuration disagrees with the selected profile or model")
    return config


def inference_profile(model_dir: Path) -> dict:
    meta = read_object(model_dir / "model_metadata.json")
    if (meta.get("xgboost_decision_threshold") != INFERENCE["classification_threshold"]
            or meta.get("severity_thresholds") != INFERENCE["severity_thresholds"]
            or meta.get("trigger_candidate_threshold") != INFERENCE["trigger_candidate_threshold"]):
        raise ValueError("Model metadata does not match model_inference_v1")
    return {**INFERENCE, "model": "XGBoost", "model_sha256": sha256(model_dir / "xgboost_model.json"),
            "metadata_sha256": sha256(model_dir / "model_metadata.json")}


@dataclass(frozen=True)
class Selection:
    profile_id: str
    source: str
    inference: dict

    @property
    def config(self) -> TriggerConfig:
        return PROFILES[self.profile_id]

    def describe(self) -> dict:
        return {"profile_id": self.profile_id, "version": 1, "source": self.source,
                "score_column": SCORE_COLUMN, **asdict(self.config),
                "gap_policy": "Reset on missing score or gap greater than max_gap_days.",
                "justification": RATIONALE[self.profile_id], "inference": self.inference}


def select(profile: str | None = None, *, config_path: Path | None = None,
           project_config: Path = PROJECT_CONFIG, model_dir: Path = ROOT / "models",
           external_predictions: bool = False) -> Selection:
    """Resolve exactly one complete trigger profile, never merge fields."""
    if profile is not None and config_path is not None:
        raise ValueError("Choose either a profile or a configuration file")
    source = "explicit"
    if profile is None and config_path is None:
        if "CIE_TRIGGER_PROFILE" in os.environ:
            profile, source = os.environ["CIE_TRIGGER_PROFILE"], "CIE_TRIGGER_PROFILE"
        elif external_predictions:
            profile, source = LEGACY, "external predictions compatibility default"
        else:
            config_path, source = project_config, "project trigger_config.json"
    if config_path is not None:
        config = load_trigger_config(config_path, model_dir=model_dir)
        profile = next((key for key, value in PROFILES.items() if value == config), None)
        if profile is None:
            raise ValueError("Configuration does not match a known trigger profile")
    if profile not in PROFILES:
        raise ValueError(f"Unknown trigger profile {profile!r}")
    return Selection(profile, source, inference_profile(model_dir))


def write_export(frame, path: Path, metadata: dict, sidecar: Path | None = None) -> Path:
    """Create an exclusive pair. Never truncate a previous run or its evidence."""
    sidecar = sidecar or path.with_suffix(path.suffix + ".json")
    if path.resolve() == sidecar.resolve() or path.exists() or sidecar.exists():
        raise FileExistsError("Choose unused, distinct CSV and metadata paths")
    for target in (path, sidecar):
        target.parent.mkdir(parents=True, exist_ok=True)
    # Serialize both small outputs before creating either file. Publish the CSV last.
    csv = frame.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8")
    payload = {**metadata, "history_sha256": hashlib.sha256(csv).hexdigest()}
    serialized = json.dumps(payload, indent=2, allow_nan=False)
    with sidecar.open("x", encoding="utf-8") as stream:
        stream.write(serialized + "\n")
    with path.open("xb") as stream:
        stream.write(csv)
    return sidecar
