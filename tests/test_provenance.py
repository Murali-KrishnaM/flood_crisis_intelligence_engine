"""Real-data reconciliation and local-only manifest failure cases."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from data_audit import main
from integrity_audit import run_integrity
from pipeline_common import load_json_file, write_csv
from source_provenance import inventory, local_digest


@pytest.fixture
def sample(tmp_path):
    raw = tmp_path / "Datasets/raw"
    for kind, id_key, station, payload in [
        ("arg", "argid", "A", {"argid": "A", "date_val": "01-01-2024",
                               "dailyrainfall": 2, "h09_30": -1, "h10_30": 2}),
        ("reservoir", "tankid", "R", {"tankid": "R", "date": "2024-01-01T00:00:00",
                                      "time": "1:15 PM", "storage": "7.0"}),
    ]:
        base = raw / "rtff" / kind
        (base / station).mkdir(parents=True)
        file = base / station / "2024-01-01_2024-01-08.json"
        content = json.dumps([payload])
        file.write_text(json.dumps(content) if kind == "reservoir" else content)
        (base / "_manifest.csv").write_text(
            f"{id_key},sdate,edate,rows,bytes,fetched_at\n"
            f"{station},2024-01-01,2024-01-08,1,{file.stat().st_size},2025-01-01T08:09:10.0123\n")
    (raw / "rainfall").mkdir()
    shutil.copyfile(ROOT / "tests/fixtures/rainfall/sample.csv", raw / "rainfall/source.csv")
    return tmp_path


def test_isolated_run_and_checksum(sample):
    before = {p: local_digest(p) for p in (sample / "Datasets/raw").rglob("*") if p.is_file()}
    assert main(["--integrity", "--root", str(sample), "--run-id", "sample"]) == 0
    out = sample / "Datasets/audits/sample"
    report = json.loads((out / "quality.json").read_text())
    assert report["status"] == "complete"
    for filename, digest in report["output_sha256"].items():
        assert hashlib.sha256((out / filename).read_bytes()).hexdigest() == digest
    assert report["rainfall"]["negative_hours"] == 1
    assert report["historical"]["eligible_station_dates"] == 4
    assert not (sample / "Datasets/processed").exists()
    assert before == {p: local_digest(p) for p in before}
    with pytest.raises(FileExistsError):
        run_integrity(sample, "sample")
    with pytest.raises(ValueError):
        run_integrity(sample, "../raw")
    raw_rows = pd.read_csv(out / "canonical_rainfall.csv")
    assert raw_rows.rainfall_value.tolist() == [-1, 2]
    assert pd.isna(raw_rows.analytical_rainfall.iloc[0])
    reservoir = pd.read_csv(out / "canonical_reservoir.csv", dtype=str)
    assert reservoir.observation_timestamp.iloc[0] == "2024-01-01 13:15:00"
    assert reservoir.date_source.iloc[0] == "2024-01-01T00:00:00"
    assert reservoir.observation_time.iloc[0] == "1:15 PM"
    assert reservoir.storage_raw.iloc[0] == "7.0"


@pytest.mark.parametrize("problem", ["missing_file", "byte_mismatch", "row_mismatch",
                                      "duplicate_manifest_reference", "unreadable_tile"])
def test_provenance_reports_discrepancies(sample, problem):
    base = sample / "Datasets/raw/rtff/arg"
    manifest = base / "_manifest.csv"
    tile = next((base / "A").glob("*.json"))
    if problem == "missing_file":
        tile.unlink()
    elif problem == "byte_mismatch":
        tile.write_text(tile.read_text() + " ")
    elif problem == "row_mismatch":
        manifest.write_text(manifest.read_text().replace(",1,", ",3,"))
    elif problem == "duplicate_manifest_reference":
        manifest.write_text(manifest.read_text() + manifest.read_text().splitlines()[1] + "\n")
    else:
        tile.write_text("not json")
    report = run_integrity(sample, "broken")
    assert report["status"] == "degraded"
    output = sample / "Datasets/audits/broken"
    files = pd.read_csv(output / "files.csv")
    assert files.integrity_status.str.contains(problem).any()
    assert not (output / "historical_analytical.csv").exists()
    assert not (output / "canonical_rainfall.csv").exists()


def test_bad_manifest_never_resolves_external_paths(sample):
    manifest = sample / "Datasets/raw/rtff/arg/_manifest.csv"
    manifest.write_text(manifest.read_text().replace("A,", "../other,"))
    with pytest.raises(ValueError, match="Invalid station"):
        inventory(sample)


def test_no_overwrite_existing_audits(tmp_path):
    path = tmp_path / "evidence.csv"
    path.write_text("original")
    with pytest.raises(FileExistsError):
        write_csv(pd.DataFrame({"a": [1]}), path)
    assert path.read_text() == "original"


def test_sources_and_files_preserve_acquisition_evidence(sample):
    sources, files = inventory(sample)
    assert set(files.source_id) == set(sources.source_id)
    row = files.loc[files.source_id.eq("rtff_arg:A")].iloc[0]
    assert row.manifest_data_row == 1
    assert row.fetched_at == "2025-01-01T08:09:10.0123"
    assert row.local_sha256 == local_digest(sample / row.source_file)
    assert row.hash_origin == "local_recalculation" and pd.isna(row.acquisition_sha256)
    assert row.acquisition_timezone == "unknown" and row.redistribution == "unknown"
    old = files.loc[files.role.eq("historical")].iloc[0]
    assert pd.isna(old.fetched_at) and pd.isna(old.manifest_file)


def test_local_manifest_reconciliation():
    sources, files = inventory(ROOT)
    assert sources.source_id.is_unique
    assert files.source_file.is_unique
    assert files.local_sha256.str.fullmatch("[a-f0-9]{64}").all()
    manifested = files[files.manifest_data_row.notna()]
    assert len(manifested) == 1678
    assert manifested.integrity_status.eq("matched").all()
    assert manifested.local_bytes.eq(manifested.declared_bytes).all()
    assert manifested.local_rows.eq(manifested.declared_rows).all()
    assert manifested.fetched_at.notna().all()
    extras = files[files.integrity_status.eq("unlisted_tile")]
    assert len(extras) == 4 and extras.local_rows.sum() == 7
    assert extras.fetched_at.isna().all()


def test_raw_negative_lineage():
    from rtff_arg_processor import process_arg_directory

    raw = ROOT / "Datasets/raw/rtff/arg"
    hours, days, _, _ = process_arg_directory(raw, ROOT)
    negative = hours[hours.rainfall_value.lt(0)]
    assert len(negative) == 69 and negative.station_id.nunique() == 3
    assert negative.exclusion_reason.eq("negative_unresolved").all()
    assert negative.analytical_rainfall.isna().all()
    assert days.daily_quality.eq("negative_unresolved").sum() == 1
    for row in negative.itertuples():
        tile, _ = load_json_file(ROOT / row.source_file)
        assert tile[row.source_record_index][row.source_hour_label] == row.rainfall_value


def test_historical_reconciliation():
    from rainfall_csv_processor import audit_rainfall, read_rainfall_csv

    file, = (ROOT / "Datasets/raw/rainfall").rglob("*.csv")
    raw, _ = read_rainfall_csv(file)
    audit = audit_rainfall(raw, file.relative_to(ROOT).as_posix())
    rows, analytical = audit["rows"], audit["analytical"]
    assert len(raw) == len(rows) == 21416
    assert rows.full_row_duplicate_later_copy.sum() == 1361
    assert rows.exact_duplicate_later_copy.sum() == 1358
    assert len(audit["conflicts"]) == 86
    assert len(analytical) == 19883
    assert not analytical.duplicated(["station", "parsed_date"]).any()
    conflict = rows[rows.record_status.eq("conflicting_source_versions")]
    assert len(conflict) == 175 and not conflict.analytical_eligible.any()
    assert conflict.merge(analytical, on=["station", "parsed_date"]).empty
    lineage = analytical.source_data_rows.str.split("|", regex=False).explode().astype(int)
    assert lineage.is_unique
    assert set(lineage) == set(rows.source_data_row) - set(conflict.source_data_row)
@pytest.mark.parametrize("fault", ["incomplete_row", "duplicate_header", "no_manifest"])
def test_malformed_manifest_fails_without_analytical_outputs(sample, fault):
    manifest = sample / "Datasets/raw/rtff/arg/_manifest.csv"
    if fault == "no_manifest":
        manifest.unlink()
    elif fault == "duplicate_header":
        manifest.write_text(manifest.read_text().replace("bytes,", "bytes,bytes,"))
    else:
        manifest.write_text(manifest.read_text() + "A,2024-02-01\n")
    with pytest.raises((FileNotFoundError, ValueError)):
        run_integrity(sample, "malformed")
    assert not (sample / "Datasets/audits/malformed").exists()


def test_rebuild_from_local_tiles_matches_archives(tmp_path):
    from datetime import datetime

    report = run_integrity(ROOT, "comparison", audit_parent=tmp_path)
    out = tmp_path / "comparison"
    assert report["status"] == "complete"
    assert report["rainfall"]["canonical_negative_hours"] == 62
    assert report["rainfall"]["eligible_daily_measurements"] == 5243
    assert report["reservoir"]["conflict_groups"] == 8
    assert report["reservoir"]["waterlevel_reviews"] == 1
    assert report["historical"]["eligible_station_dates"] == 19883
    assert len(report["output_sha256"]) == 19
    for filename, digest in report["output_sha256"].items():
        assert local_digest(out / filename) == digest
    for label, id_col, measurements in [
        ("rainfall", "station_id", ["rainfall_value", "source_daily_rainfall"]),
        ("reservoir", "reservoir_id", ["waterlevel", "storage", "inflow_total", "outflow_total"]),
    ]:
        name = f"canonical_{label}.csv"
        old = pd.read_csv(ROOT / "Datasets/processed" / name, low_memory=False)
        old = old[old[id_col] != "_meta"]
        new = pd.read_csv(out / name, low_memory=False)
        keys = ["source_file", "source_record_index", "observation_time"]
        columns = [id_col, "observation_date", "record_status"] + measurements
        assert not new.duplicated(keys).any()
        pd.testing.assert_frame_equal(old.set_index(keys).sort_index()[columns],
                                      new.set_index(keys).sort_index()[columns], check_exact=True)
        if label == "rainfall":
            assert new.analytical_rainfall.dropna().ge(0).all()
        else:
            timestamps = [datetime.strptime(d + " " + t, "%Y-%m-%d %I:%M %p").isoformat(sep=" ")
                          for d, t in zip(new.observation_date, new.observation_time)]
            assert timestamps == new.observation_timestamp.tolist()
            assert new.groupby(id_col).observation_timestamp.apply(lambda s: s.is_monotonic_increasing).all()


def test_cli_rejects_ambiguous_modes(sample):
    with pytest.raises(SystemExit) as exc:
        main(["--root", str(sample), "--integrity", "--canonical"])
    assert exc.value.code == 2
    assert not (sample / "Datasets/audits").exists()
