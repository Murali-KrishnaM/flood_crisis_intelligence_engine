"""Offline inventories and non-destructive restoration use only synthetic donor files here."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import assets
from scripts.asset_schema import Asset, validate_schema

ROOT = Path(__file__).resolve().parents[1]
RAW = "Datasets/raw/example.csv"
DATA = b"date,value\n2024-01-01,1\n"
CSV = {"kind": "csv", "columns": ["date", "value"]}


def example(path=RAW, data=DATA, schema=CSV, records=1):
    return Asset(path, hashlib.sha256(data).hexdigest(), len(data), schema, records)


def put(root, name=RAW, content=DATA):
    dest = root / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
    return dest


@pytest.mark.parametrize(
    "path",
    [
        "../Datasets/raw/file.csv",
        "C:/file.csv",
        "/root.csv",
        "Datasets/raw/a/../../.env",
        "Datasets/raw/CON.csv",
        "Datasets/raw/file.csv:stream",
        "Datasets/raw/space./x.csv",
        "Datasets/raw\\file.csv",
        "Datasets/raw//file.csv",
        "Datasets/raw/.env",
        "venv/file.csv",
        "Datasets/audits/p0b/file.csv",
        "artifacts/replay/generated/a.csv",
    ],
)
def test_paths_confined_to_reviewed_roots(path):
    with pytest.raises(ValueError):
        example(path)


def test_missing_access_and_repair_guidance(tmp_path):
    sample = [example(), example("artifacts/replay/archived.csv")]
    report = assets.run(tmp_path, sample)
    assert report["status"] == "failed"
    assert report["counts"] == {"missing": 2}
    assert [e["access"] for e in report["issues"]] == ["restricted", "repository"]
    assert all(e["action"] for e in report["issues"])
    assert report["restricted"] == 1


def test_restore_is_an_independent_copy_and_idempotent(tmp_path):
    source, target = tmp_path / "donor", tmp_path / "target"
    original = put(source)
    put(source, ".env", b"PRIVATE")
    put(source, "Datasets/raw/unapproved.csv")
    pending = assets.run(target, [example()], source=source, dry_run=True)
    assert pending["planned"] == 1 and pending["restored"] == 0 and not target.exists()
    report = assets.run(target, [example()], source=source)
    assert report["status"] == "ok" and report["restored"] == 1
    assert [p for p in target.rglob("*") if p.is_file()] == [target / RAW]
    original.write_bytes(b"changed later")
    assert (target / RAW).read_bytes() == DATA
    again = assets.run(target, [example()], source=source)
    assert again["counts"] == {"verified": 1} and again["restored"] == 0


@pytest.mark.parametrize("fault", ["absent", "different", "directory", "schema"])
def test_entire_preflight_runs_before_copy(tmp_path, fault):
    other = "Datasets/raw/b.csv"
    source, target = tmp_path / "source", tmp_path / "target"
    put(source)
    if fault == "directory":
        (source / other).mkdir()
    elif fault != "absent":
        put(source, other, DATA.replace(b",1", b",2") if fault == "different" else DATA)
    result = assets.run(
        target, [example(), example(other, records=2 if fault == "schema" else 1)], source=source
    )
    expected = {
        "absent": "missing",
        "different": "corrupt",
        "directory": "unsupported",
        "schema": "invalid_schema",
    }
    assert result["issues"][0]["state"] == expected[fault]
    assert result["issues"][0]["location"] == "source"
    assert result["status"] == "failed" and not target.exists()


def test_repair_refuses_replacement_and_missing_repository_file(tmp_path):
    source, target = tmp_path / "source", tmp_path / "target"
    archived = "artifacts/replay/archived.csv"
    put(source)
    put(source, archived)
    put(target, content=b"retain my evidence")
    result = assets.run(target, [example(), example(archived)], source=source)
    assert result["counts"] == {"corrupt": 1, "missing": 1}
    assert (target / RAW).read_bytes() == b"retain my evidence" and not (target / archived).exists()


def test_staged_bytes_are_rechecked_and_removed_on_failure(tmp_path, monkeypatch):
    source, target = tmp_path / "source", tmp_path / "target"
    put(source)

    def tamper(reader, writer):
        writer.write(DATA.replace(b"01", b"00"))

    monkeypatch.setattr(assets.shutil, "copyfileobj", tamper)
    report = assets.run(target, [example()], source=source)
    assert report["status"] == "failed" and report["restored"] == 0
    assert not list((target / RAW).parent.iterdir())


def test_exclusive_publish_does_not_clobber_concurrent_writer(tmp_path, monkeypatch):
    source, target = tmp_path / "source", tmp_path / "target"
    put(source)
    original = assets.os.link

    def race(temp, dest):
        put(target, content=b"independent")
        original(temp, dest)

    monkeypatch.setattr(assets.os, "link", race)
    assert assets.run(target, [example()], source=source)["status"] == "failed"
    assert (target / RAW).read_bytes() == b"independent"


def test_redirected_directories_cannot_supply_or_receive_data(tmp_path):
    real, target = tmp_path / "real", tmp_path / "target"
    put(real)
    target.mkdir()
    link = target / "Datasets"
    if sys.platform == "win32":
        subprocess.run(
            ["cmd", "/d", "/c", "mklink", "/J", str(link), str(real / "Datasets")], check=True
        )
    else:
        link.symlink_to(real / "Datasets", target_is_directory=True)
    for dest, source in [(target, real), (tmp_path / "absent", target)]:
        report = assets.run(dest, [example()], source=source)
        assert report["counts"] == {"unsupported": 1}


def test_unknown_type_and_unlisted_files(tmp_path):
    put(tmp_path, "Datasets/raw/sample.bin")
    report = assets.run(tmp_path, [example("Datasets/raw/sample.bin")])
    assert report["counts"] == {"unsupported": 1}
    put(tmp_path)
    assert assets.unlisted(tmp_path, [example()]) == ["Datasets/raw/sample.bin"]


@pytest.mark.parametrize(
    ("data", "schema", "records"),
    [
        (b"value,date\n1,2024-01-01\n", CSV, 1),
        (DATA + b"x\n", CSV, 2),
        (DATA, CSV, 2),
        (b"not a PDF", {"kind": "pdf"}, None),
        (b"%PDF-1.7", {"kind": "pdf"}, None),
        (b"{}", {"kind": "json", "shape": "array", "fields": ["a"]}, 1),
        (b'[{"b":1}]', {"kind": "json", "shape": "array", "fields": ["a"]}, 1),
        (b'{"a":NaN}', {"kind": "json", "shape": "object", "fields": ["a"]}, None),
        (b'{"a":1,"a":2}', {"kind": "json", "shape": "object", "fields": ["a"]}, None),
        (b"<kml/>", {"kind": "kml"}, 0),
    ],
)
def test_invalid_structures_even_with_matching_hash(tmp_path, data, schema, records):
    name = "Datasets/raw/sample." + schema["kind"]
    with pytest.raises(ValueError):
        validate_schema(put(tmp_path, name, data), example(name, data, schema, records))


def test_original_counts_nested_json_and_policy_manifest():
    full = assets.load_catalog(ROOT)
    assert len(full) == 1835 and sum(a.access == "restricted" for a in full) == 1825
    assert sum(a.path.startswith("knowledge_base/") for a in full) == 5
    assert len(assets.load_catalog(ROOT, "dashboard")) == 6
    checked = assets.run(ROOT, full)
    assert not checked["issues"], checked["issues"][:3]
    assert checked["counts"] == {"verified": 1835}


def test_cli_needs_no_installed_packages_and_report_is_exclusive(tmp_path):
    report = tmp_path / "report.json"
    cmd = [
        sys.executable,
        "-S",
        str(ROOT / "scripts/assets.py"),
        "verify",
        "--scope",
        "dashboard",
        "--report",
        str(report),
    ]
    subprocess.run(cmd, cwd=tmp_path, check=True)
    before = report.read_bytes()
    assert json.loads(before)["counts"] == {"verified": 6}
    assert subprocess.run(cmd, cwd=tmp_path, check=False).returncode != 0
    assert report.read_bytes() == before


@pytest.mark.parametrize(
    "change", ["duplicate", "wrong_horizon", "out_of_range", "infinite", "unknown_split", "label"]
)
def test_semantic_prediction_damage_is_rejected_with_valid_digest(tmp_path, change):
    path = "Datasets/processed/model_predictions.csv"
    cols = ["date", "target_date", "split", "y_true", "p_dummy", "p_logreg", "p_xgboost"]
    values = ["2024-02-28", "2024-02-29", "val", "1", "0.1", "0.2", "0.3"]
    if change == "wrong_horizon":
        values[1] = "2024-03-01"
    elif change == "out_of_range":
        values[6] = "1.01"
    elif change == "infinite":
        values[5] = "inf"
    elif change == "unknown_split":
        values[2] = "validation"
    elif change == "label":
        values[3] = "2"
    n = 2 if change == "duplicate" else 1
    raw = (",".join(cols) + "\n" + (",".join(values) + "\n") * n).encode()
    put(tmp_path, path, raw)
    sample = example(path, raw, {"kind": "csv", "columns": cols}, n)
    assert assets.inspect(tmp_path, sample) == "invalid_schema"


def test_permission_failure_is_visible(tmp_path, monkeypatch):
    put(tmp_path)

    def deny(_):
        raise PermissionError("access denied")

    monkeypatch.setattr(assets.risk_profiles, "sha256", deny)
    report = assets.run(tmp_path, [example()])
    assert report["counts"] == {"unreadable": 1}
    assert report["issues"][0]["action"]


def test_configuration_inventory_tracks_both_trigger_profiles(monkeypatch):
    monkeypatch.setitem(
        assets.risk_profiles.PROFILES,
        "legacy_trigger_v1",
        assets.risk_profiles.PROFILES["phase1_demo_v1"],
    )
    with pytest.raises(ValueError, match="Profile manifest mismatch"):
        assets.load_catalog(ROOT)
