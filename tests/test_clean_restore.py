"""Exercise the real uninstalled CLI against disposable copies of repository files."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.assets import load_catalog

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def fresh(tmp_path):
    checkout = tmp_path / "new clone"
    for name in [
        "scripts/assets.py",
        "scripts/asset_schema.py",
        "scripts/risk_profiles.py",
        "docs/baseline-03515bd.json",
        "docs/p0c/sources.json",
        "docs/p0c/protocol.json",
        *(f"docs/p0c/{file.name}" for file in (ROOT / "docs/p0c").glob("*.csv")),
        *("manifests/" + f for f in ("baseline.json", "assets.csv", "schemas.json", "profiles.json")),
        *(a.path for a in load_catalog(ROOT) if a.access == "repository"),
    ]:
        (checkout / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / name, checkout / name)
    return checkout


def cli(folder, *args, code=0):
    result = subprocess.run(
        [sys.executable, "-S", "scripts/assets.py", *args],
        cwd=folder,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == code, (result.stdout[:500], result.stderr[:500])
    assert "Traceback" not in result.stderr
    return result


def test_first_clone_before_and_after_authorized_minimal_restore(fresh):
    report = fresh / "artifacts/generated/first.json"
    cli(fresh, "verify", "--report", str(report), code=1)
    data = json.loads(report.read_bytes())
    assert data["counts"] == {"verified": 10, "missing": 1825}
    assert all(issue["access"] == "restricted" for issue in data["issues"])
    assert len(data["issues"]) == 1825 and str(ROOT) not in str(data)
    cmd = ["restore", "--scope", "dashboard", "--source", str(ROOT)]
    cli(fresh, *cmd, "--dry-run")
    assert not (fresh / "Datasets").exists()
    cli(fresh, *cmd)
    assert len([p for p in (fresh / "Datasets").rglob("*") if p.is_file()]) == 4
    assert not (fresh / "knowledge_base").exists() and not (fresh / ".env").exists()
    cli(fresh, "verify", "--scope", "dashboard")
    target = fresh / "Datasets/metadata/trigger_config.json"
    damaged = target.read_bytes().replace(b"0.15", b"0.25")
    target.write_bytes(damaged)
    issue = cli(fresh, *cmd, code=1)
    assert "corrupt" in issue.stdout and target.read_bytes() == damaged


@pytest.mark.parametrize(
    "location",
    [
        "Datasets/metadata/trigger_config.json",
        "knowledge_base/report.json",
        "manifests/copy.json",
        ".git/data.json",
    ],
)
def test_report_cannot_create_fake_input_or_repository_metadata(fresh, location):
    cli(fresh, "verify", "--report", location, code=2)
    assert not (fresh / location).exists()


@pytest.mark.parametrize("name", ["assets.csv", "schemas.json", "profiles.json"])
def test_integrity_check_blocks_changed_catalog_before_any_writes(fresh, name):
    path = fresh / "manifests" / name
    path.write_bytes(path.read_bytes() + b" ")
    cli(fresh, "restore", "--source", str(ROOT), code=2)
    assert not (fresh / "Datasets").exists()


def test_catalog_must_agree_with_the_approved_capture_register(fresh):
    register = fresh / "docs/p0c/sources.json"
    content = json.loads(register.read_bytes())
    content["sources"][0]["sha256"] = "0" * 64
    register.write_text(json.dumps(content), encoding="utf-8")
    cli(fresh, "verify", code=2)


@pytest.mark.parametrize("name", ["sources.json", "classifier.csv"])
def test_full_preflight_rejects_checkout_line_ending_drift(fresh, name):
    path = fresh / "docs/p0c" / name
    original = path.read_bytes()
    changed = (
        original.replace(b"\r\n", b"\n") if b"\r\n" in original else original.replace(b"\n", b"\r\n")
    )
    assert changed != original
    path.write_bytes(changed)
    result = cli(fresh, "verify", code=2)
    assert name in result.stderr


def test_full_scope_flags_unexpected_file_without_copying_or_deleting_it(fresh):
    unexpected = fresh / "Datasets/raw/other.unsupported"
    unexpected.parent.mkdir(parents=True)
    unexpected.write_bytes(b"private value")
    result = cli(fresh, "verify", code=1)
    assert "unlisted" in result.stdout and "private value" not in result.stdout
    assert unexpected.read_bytes() == b"private value"
