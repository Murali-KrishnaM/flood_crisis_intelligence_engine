"""Reconstruct Phase I comparisons offline, in a fresh private run directory."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path, PureWindowsPath

import assets
import integrity_audit
import measurement_audit
import numpy as np
import pandas as pd
import reassessment
import replay_risk
import risk_config as cfg
import risk_trigger
import spatial_audit
from asset_schema import Asset, require
from risk_data import load_daily_station_rainfall
from risk_features import FEATURE_COLUMNS, build_daily_panel, prepare_dataset
from risk_inference import load_model_bundle, predict_risk_frame
from risk_profiles import DEMO, LEGACY, read_object, sha256

ROOT = cfg.PROJECT_ROOT
GENERATED = ROOT / "artifacts/generated"
REPLAY_INPUTS = {
    "Datasets/processed/rtff_arg_day_records.csv",
    "Datasets/processed/model_predictions.csv",
    "models/feature_columns.json",
    "models/model_metadata.json",
    "models/xgboost_model.json",
}
RESEARCH_INPUTS = {"Datasets/metadata/model_evaluation.json", "Datasets/metadata/stations.csv"}


def inputs(catalog: list[Asset], stage: str) -> list[Asset]:
    """Do not require the already-derived comparisons as inputs to their own reconstruction."""
    selected = []
    for asset in catalog:
        name = asset.path
        if (
            stage in {"all", "audit"}
            and name.startswith(("Datasets/raw/", "knowledge_base/"))
            or stage in {"all", "replay"}
            and name in REPLAY_INPUTS
            or stage == "all"
            and (name in RESEARCH_INPUTS or name.startswith("Datasets/research/p0c/"))
        ):
            selected.append(asset)
    return selected


def compare_quality(folder: Path, actual: dict, expected: dict) -> None:
    """Normalize just the run timestamp in each of the two timestamped outputs."""
    name = "historical_quality.csv"
    path = folder / name
    require(sha256(path) == actual["output_sha256"][name], "historical_quality.csv output mismatch")
    raw = path.read_bytes()
    match = re.search(rb"(?m)^provenance,audit_utc,([^,\r\n]+),", raw)
    require(match is not None, "Missing historical_quality.csv timestamp")
    stamp = datetime.fromisoformat(match[1].decode("ascii"))
    require(stamp.tzinfo is not None, "Expected historical_quality.csv timestamp with timezone")
    normalized = raw[: match.start(1)] + expected["audit_utc"].encode("ascii") + raw[match.end(1) :]
    checksum = hashlib.sha256(normalized).hexdigest()
    require(
        checksum == expected["output_sha256"][name], "historical_quality.csv changed beyond timestamp"
    )
    digests = {**actual["output_sha256"], name: checksum}
    require(
        {**actual, "audit_utc": expected["audit_utc"], "output_sha256": digests} == expected,
        "P0-B audit totals, statuses or output checksums differ",
    )


def replay(output: Path) -> dict:
    output.mkdir()
    rows, _ = load_daily_station_rainfall(cfg.DEFAULT_RAINFALL_SOURCE)
    frame, _ = prepare_dataset(build_daily_panel(rows, cfg.WINDOW_START, cfg.WINDOW_END))
    features = output / "model_features.csv"
    frame.reset_index().to_csv(features, index=False, mode="x")
    archive = read_object(ROOT / "docs/baseline-03515bd.json")["artifacts"]
    require(
        sha256(features) == archive["Datasets/processed/model_features.csv"]["sha256"],
        "Historical feature file differs",
    )
    eligible = frame[frame["eligible"]]
    bundle = load_model_bundle()
    require(bundle["feature_columns"] == FEATURE_COLUMNS, "Inconsistent model feature order")
    scores = predict_risk_frame(eligible, bundle)["risk_score"].to_numpy()
    predictions = pd.read_csv(cfg.PROCESSED_DIR / "model_predictions.csv")
    require(
        eligible.index.strftime("%Y-%m-%d").tolist() == predictions.date.tolist(),
        "Prediction dates differ",
    )
    original = predictions.p_xgboost.to_numpy()
    require(
        np.array_equal(scores.astype(np.float32), original.astype(np.float32)),
        "Frozen XGBoost predictions differ at native precision",
    )
    pd.DataFrame({"date": predictions.date, "p_xgboost": scores}).to_csv(
        output / "rescored.csv", index=False, mode="x"
    )

    exports = read_object(ROOT / "docs/replay-interpretations.json")["exports"]
    counts = {}
    for original_path, record in exports.items():
        expected = record["reproduction"]
        profile = expected["effective_config"]["profile_id"]
        require(profile in (DEMO, LEGACY), "Unknown archived profile")
        csv = output / Path(original_path).name
        history = output / f"{profile}.csv"
        args = [
            "--start",
            expected["start"],
            "--end",
            expected["end"],
            "--with-trigger",
            "--profile",
            profile,
            "--output",
            str(csv),
        ]
        # The existing interactive commands print example observations. Keep the batch report aggregate.
        with redirect_stdout(io.StringIO()):
            require(replay_risk.main(args) == 0, "Replay failed")
            require(
                risk_trigger.main(["--profile", profile, "--history-out", str(history)]) == 0,
                "Trigger failed",
            )
        require(
            sha256(csv) == record["original_sha256"]
            and read_object(csv.with_suffix(".csv.json")) == expected,
            f"Replay or provenance differs for {profile}",
        )
        meta = read_object(history.with_suffix(".csv.json"))
        require(
            meta["effective_config"] == expected["effective_config"]
            and meta["history_sha256"] == sha256(history),
            "History sidecar mismatch",
        )
        if profile == DEMO:
            require(
                sha256(history) == archive["Datasets/processed/risk_trigger_history.csv"]["sha256"],
                "Archived trigger history differs",
            )
        counts[profile] = len(pd.read_csv(csv))
        require(counts[profile] == record["rows"], "Replay row count changed")
    require(set(counts) == {DEMO, LEGACY}, "Incomplete replay comparisons")
    return {
        "feature_rows": len(frame),
        "score_rows": len(scores),
        "max_abs_error": float(np.max(abs(original - scores))),
        "replay_rows": counts,
    }


def research(output: Path) -> dict:
    measurement_audit.measure(output / "p0b", output / "measurement_audit")
    spatial_audit.run_spatial(ROOT, output / "spatial_audit")
    reassessment.run(output / "reassessment")
    tables = 0
    for name, folder in (
        ("measurements", "measurement_audit"),
        ("spatial", "spatial_audit"),
        ("protocol", "reassessment"),
    ):
        filename = f"{name}.json"
        current = read_object(output / folder / filename)
        require(current == read_object(ROOT / "docs/p0c" / filename), f"P0-C {name} differs")
        for file, digest in current["outputs"].items():
            require(sha256(output / folder / file) == digest, f"P0-C table changed in {folder}")
            tables += 1
    assets.check_research_checkout(ROOT)
    return {"tables": tables}


def regenerate(run_id: str, stage: str, *, parent: Path = GENERATED) -> dict:
    require(
        re.fullmatch("[a-zA-Z0-9_-]+", run_id) and not PureWindowsPath(run_id).is_reserved(),
        "Use a simple new run name",
    )
    require(stage in {"all", "audit", "replay"}, "Unknown stage")
    output = parent / run_id
    if output.exists():
        raise FileExistsError("Choose a new run ID")
    if parent == GENERATED:
        require(
            assets.location(ROOT, "artifacts/generated/" + run_id) == "missing", "Unsafe run directory"
        )
    catalog = assets.load_catalog(ROOT)
    selected = inputs(catalog, stage)
    if stage != "replay":
        extra = assets.unlisted(ROOT, catalog)
        require(
            not any(name.startswith(("Datasets/raw/", "knowledge_base/")) for name in extra),
            "Unexpected audit inputs. Run scripts/assets.py verify",
        )
    checked = assets.run(ROOT, selected)
    require(
        checked["status"] == "ok", "Required inputs failed verification. Run scripts/assets.py verify"
    )
    output.mkdir(parents=True, exist_ok=False)
    report = {"stage": stage, "inputs": {item.path: item.sha256 for item in selected}}
    if stage in {"all", "replay"}:
        report["replay"] = replay(output / "replay")
    if stage in {"all", "audit"}:
        result = integrity_audit.run_integrity(ROOT, "p0b", audit_parent=output)
        compare_quality(output / "p0b", result, read_object(ROOT / "docs/p0b-quality.json"))
        report["audit"] = {"tables": len(result["output_sha256"])}
    if stage == "all":
        report["research"] = research(output)
    require(assets.run(ROOT, selected)["status"] == "ok", "An input changed during the run")
    report["outputs"] = {
        p.relative_to(output).as_posix(): sha256(p) for p in sorted(output.rglob("*")) if p.is_file()
    }
    with (output / "complete.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True, help="unused name below artifacts/generated")
    parser.add_argument("--stage", choices=["audit", "replay", "all"], default="all")
    args = parser.parse_args(argv)
    try:
        report = regenerate(args.run_id, args.stage)
    except (ValueError, OSError, KeyError, RuntimeError) as exc:
        print(f"Regeneration incomplete. {exc}", file=sys.stderr)
        return 1
    print(
        f"Verified {len(report['outputs'])} outputs. See artifacts/generated/{args.run_id}/complete.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
