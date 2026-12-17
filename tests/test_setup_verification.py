"""Regression coverage for independent Git history, Python runtime and offline media checks."""

import json
import shutil
from pathlib import Path

from scripts import verify_setup as setup

ROOT = Path(__file__).resolve().parents[1]


def test_baseline_includes_committed_and_workstation_bytes():
    result = setup.baseline(ROOT)
    assert result["git_blobs"] == 56
    assert result["source_checkout_matches"] == 32
    assert result["checkout_crlf"] == 31
    assert not result["issues"]


def test_cannot_accept_an_altered_blob_or_incomplete_manifest(tmp_path):
    folder = tmp_path / "manifests"
    folder.mkdir()
    (tmp_path / "docs").mkdir()
    shutil.copy(ROOT / "docs/baseline-03515bd.json", tmp_path / "docs")
    data = json.loads((ROOT / "manifests/baseline.json").read_bytes())
    data["blobs"]["app.py"]["sha256"] = "a" * 64
    del data["blobs"]["requirements.txt"]
    (folder / "baseline.json").write_text(json.dumps(data))
    result = setup.baseline(ROOT, manifest_root=tmp_path)
    assert any("app.py" in msg for msg in result["issues"])
    assert any("requirements.txt" in msg for msg in result["issues"])


def test_requirements_and_frozen_wheels_align():
    env, packages = setup.specification(ROOT)
    assert len(packages) == len(env["wheels"]) == 42
    assert len(set(env["wheels"].values())) == 42
    assert packages["playwright"] == "1.63.0"


def test_missing_and_changed_media_are_diagnostic(tmp_path):
    folder = tmp_path / "wheels"
    folder.mkdir()
    (folder / "test.whl").write_bytes(b"wrong wheel")
    expected = {"test.whl": "a" * 64, "missing.whl": "b" * 64}
    assert setup.wheel_issues(folder, expected) == ["corrupt test.whl", "missing missing.whl"]
    browser = setup.specification(ROOT)[0]["browser"]
    assert "missing" in setup.browser_issues(tmp_path, browser)[0]


def test_python_report_detects_drift_and_missing_distributions(monkeypatch):
    def version(name):
        if name == "pandas":
            raise setup.metadata.PackageNotFoundError(name)
        return "0.0.0"

    monkeypatch.setattr(setup.metadata, "version", version)
    issues = setup.environment(ROOT)["issues"]
    assert "missing pandas" in issues
    assert any("xgboost" in item for item in issues)


def test_dependency_changes_require_refreshing_record(tmp_path):
    import pytest

    (tmp_path / "manifests").mkdir()
    shutil.copy(ROOT / "manifests/environment.json", tmp_path / "manifests")
    shutil.copy(ROOT / "requirements-win-py310.lock", tmp_path)
    (tmp_path / "requirements.txt").write_text("Flask>=3\n")
    with pytest.raises(ValueError, match="Dependency record mismatch"):
        setup.specification(tmp_path)


def test_browser_check_covers_more_than_the_executable(tmp_path):
    import hashlib

    folder = tmp_path / "bin"
    folder.mkdir()
    path = folder / "shell.exe"
    path.write_bytes(b"example")
    digest = hashlib.sha256(f"{setup.sha256(path)}  shell.exe\n".encode()).hexdigest()
    browser = {
        "directory": "bin",
        "revision": "1",
        "executable": "shell.exe",
        "files": 1,
        "tree_sha256": digest,
    }
    assert not setup.browser_issues(tmp_path, browser)
    (folder / "unlisted.dll").write_bytes(b"new")
    assert "changed" in setup.browser_issues(tmp_path, browser)[0]
