"""Read-only contracts for the preserved snapshot. No third-party imports or pickle loading."""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PureWindowsPath

if __package__:
    from . import risk_profiles
else:
    import risk_profiles

RESTRICTED = (
    "Datasets/raw",
    "Datasets/metadata",
    "Datasets/processed",
    "Datasets/research/p0c",
    "knowledge_base",
)
REPOSITORY = ("models", "artifacts/plots", "artifacts/replay")
DASHBOARD = {
    "Datasets/metadata/trigger_config.json",
    "Datasets/processed/model_predictions.csv",
    "Datasets/processed/rtff_arg_day_records.csv",
    "Datasets/processed/canonical_reservoir.csv",
    "models/model_metadata.json",
    "models/xgboost_model.json",
}
KINDS = {"csv", "json", "kml", "pdf", "png", "joblib", "html", "txt", "md", "log"}


@dataclass(frozen=True)
class Asset:
    path: str
    sha256: str
    size: int
    schema: dict
    records: int | None

    def __post_init__(self):
        for part in self.path.split("/"):
            if (
                not part
                or part.startswith(".")
                or part.endswith((" ", "."))
                or PureWindowsPath(part).is_reserved()
                or re.search(r'[\x00-\x1f<>:"\\|?*]', part)
            ):
                raise ValueError("Unsafe asset path")
        if self.access == "repository" and self.path.rsplit("/", 1)[0] not in REPOSITORY:
            raise ValueError("Unknown asset collection")
        if (
            self.size < 1
            or not re.fullmatch("[0-9a-f]{64}", self.sha256)
            or self.records is not None
            and self.records < 0
        ):
            raise ValueError("Invalid size, hash or record count")

    @property
    def access(self) -> str:
        if any(self.path.startswith(prefix + "/") for prefix in RESTRICTED):
            return "restricted"
        return "repository"

    @property
    def supported(self) -> bool:
        kind = self.schema["kind"]
        return (
            kind in KINDS
            and self.path.endswith("." + kind)
            and (kind != "joblib" or self.path == "models/baseline_logreg.joblib")
        )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _predictions(row: dict, previous: date | None) -> date:
    issued = date.fromisoformat(row["date"])
    target = date.fromisoformat(row["target_date"])
    require(previous is None or previous < issued, "Prediction dates must increase")
    require((target - issued).days == 1, "Expected a next-day target")
    require(
        row["split"] in {"train", "val", "test"} and row["y_true"] in {"0", "1"},
        "Invalid split or label",
    )
    for column in ("p_dummy", "p_logreg", "p_xgboost"):
        require(0 <= float(row[column]) <= 1, "Invalid probability")
    return issued


def _csv(path: Path, asset: Asset) -> None:
    schema = asset.schema
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = next(reader, None)
        require(columns == schema["columns"], "Unexpected CSV header")
        widths = schema.get("row_widths")
        count = 0
        previous = None
        for count, row in enumerate(reader, 1):
            # One archived acquisition log changes layout after the sixth record.
            width = len(columns) if widths is None else widths[count - 1] if count <= len(widths) else -1
            require(len(row) == width, "Unexpected CSV record width")
            if asset.path == "Datasets/processed/model_predictions.csv":
                previous = _predictions(dict(zip(columns, row)), previous)
        require(count == asset.records, "Unexpected CSV record count")


def _json(path: Path, asset: Asset) -> None:
    schema = asset.schema
    data = path.read_text(encoding="utf-8-sig")
    for _ in range(2 if schema.get("encoded") else 1):
        require(isinstance(data, str), "Expected JSON text")
        data = json.loads(
            data,
            object_pairs_hook=risk_profiles._unique_object,
            parse_constant=risk_profiles._invalid_constant,
        )
    shape = schema["shape"]
    if shape == "object":
        require(isinstance(data, dict) and data.keys() == set(schema["fields"]), "Invalid JSON object")
        if "features" in data:
            require(
                isinstance(data["features"], list) and len(data["features"]) == asset.records,
                "Unexpected feature count",
            )
    elif shape == "array":
        require(isinstance(data, list) and len(data) == asset.records, "Invalid JSON array")
        for item in data:
            require(
                isinstance(item, dict) and item.keys() == set(schema["fields"]), "Invalid JSON record"
            )
    elif shape == "strings":
        require(
            isinstance(data, list)
            and len(data) == asset.records
            and all(isinstance(item, str) and item for item in data),
            "Invalid string list",
        )
    else:
        raise ValueError("Unknown JSON shape")

    if asset.path == "Datasets/metadata/trigger_config.json":
        require(
            risk_profiles.load_trigger_config(path) == risk_profiles.PROFILES[risk_profiles.DEMO],
            "Unexpected project profile",
        )
    elif asset.path == "models/feature_columns.json":
        require(data == schema["features"], "Feature list mismatch")
    elif asset.path == "models/model_metadata.json":
        require(data["feature_columns"] == schema["features"], "Metadata feature mismatch")
        for key, field in (
            ("xgboost_decision_threshold", "classification_threshold"),
            ("severity_thresholds", "severity_thresholds"),
            ("trigger_candidate_threshold", "trigger_candidate_threshold"),
        ):
            require(data[key] == risk_profiles.INFERENCE[field], "Unexpected inference settings")
    elif asset.path == "models/xgboost_model.json":
        learner = data["learner"]
        require(
            learner["feature_names"] == schema["features"]
            and int(learner["learner_model_param"]["num_feature"]) == len(schema["features"])
            and learner["objective"]["name"] == "binary:logistic",
            "Model feature or objective mismatch",
        )


def validate_schema(path: Path, asset: Asset) -> None:
    """Check structure only after bytes match. Do not interpret source units or extract PDF text."""
    require(asset.supported, "Unsupported file type")
    kind = asset.schema["kind"]
    if kind == "csv":
        _csv(path, asset)
    elif kind == "json":
        _json(path, asset)
    elif kind == "kml":
        namespace = "{http://www.opengis.net/kml/2.2}"
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            raise ValueError("Invalid KML") from exc
        require(
            root.tag == namespace + "kml"
            and len(root.findall(".//" + namespace + "Placemark")) == asset.records,
            "Unexpected KML structure",
        )
    elif kind in {"pdf", "png"}:
        with path.open("rb") as stream:
            header = stream.read(16)
            stream.seek(max(asset.size - 1024, 0))
            trailer = stream.read()
        if kind == "pdf":
            require(header.startswith(b"%PDF-") and b"%%EOF" in trailer, "Invalid PDF envelope")
        else:
            require(
                header == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                and trailer.endswith(b"IEND\xaeB\x60\x82"),
                "Invalid PNG envelope",
            )
    elif kind != "joblib":  # Treat the archived binary as opaque, hash-only evidence.
        text = path.read_text(encoding="utf-8-sig").strip()
        require(bool(text) and "\x00" not in text, "Invalid text")
        if kind == "html":
            require(
                bool(re.search(r"<(html|div)\b", text, re.IGNORECASE)),
                "Expected HTML or an HTML fragment",
            )
