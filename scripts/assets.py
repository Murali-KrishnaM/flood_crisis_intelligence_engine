"""Verify a trusted local inventory and restore missing custodian-supplied files offline."""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import stat
import sys
import tempfile
from collections import Counter
from dataclasses import asdict
from pathlib import Path

if __package__:
    from . import risk_profiles
    from .asset_schema import (
        DASHBOARD,
        REPOSITORY,
        RESTRICTED,
        Asset,
        require,
        validate_schema,
    )
else:
    import risk_profiles
    from asset_schema import (
        DASHBOARD,
        REPOSITORY,
        RESTRICTED,
        Asset,
        require,
        validate_schema,
    )

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = {
    "corrupt": "Preserve the mismatching file separately and obtain a byte-identical authorized copy.",
    "unsupported": "Use regular files and directories from the reviewed snapshot. Check links and formats.",
    "invalid_schema": "Preserve the input and reconcile its structure with the reviewed schema.",
    "unreadable": "Check local read access to every path component and retry.",
    "unlisted": "Keep unlisted files separately from the frozen inventory. Review provenance before inclusion.",
    "copy_failed": "Check space, permissions and hard-link support. Reverify the source and retry in a safe tree.",
}


def _profiles(folder: Path) -> list[str]:
    profile = risk_profiles.read_object(folder / "profiles.json")
    features = profile.pop("feature_order")
    expected = {
        "version": 1,
        "project_default": risk_profiles.DEMO,
        "score_column": risk_profiles.SCORE_COLUMN,
        "triggers": {k: asdict(v) for k, v in risk_profiles.PROFILES.items()},
        "inference": risk_profiles.INFERENCE,
    }
    require(
        profile == expected and len(features) == len(set(features)) == 21, "Profile manifest mismatch"
    )
    return features


class CheckoutError(ValueError):
    """A tracked research reference differs from the bytes recorded by P0-C."""


def check_research_checkout(root: Path) -> None:
    folder = root / "docs/p0c"
    protocol = risk_profiles.read_object(folder / "protocol.json")
    expected = {"sources.json": protocol["geography"]["source_registry_sha256"]}
    for name in ("calibration.csv", "classifier.csv", "persistence.csv", "station_sensitivity.csv"):
        expected[name] = protocol["outputs"][name]
    for name, digest in expected.items():
        file = folder / name
        if not file.is_file() or risk_profiles.sha256(file) != digest:
            raise CheckoutError(
                f"Check docs/p0c/{name} against Git and the pinned .gitattributes line endings"
            )


def load_catalog(root: Path, scope: str = "full") -> list[Asset]:
    folder = root / "manifests"
    baseline = risk_profiles.read_object(folder / "baseline.json")
    index = baseline["inventory"]
    require(
        scope in {"full", "dashboard"} and baseline["version"] == 1, "Unsupported inventory or scope"
    )
    for filename in ("assets.csv", "schemas.json", "profiles.json"):
        require(
            risk_profiles.sha256(folder / filename) == index["sha256"][filename],
            f"Inventory checksum failed for {filename}",
        )
    features = _profiles(folder)
    schemas = risk_profiles.read_object(folder / "schemas.json")
    assets = {}
    with (folder / "assets.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(
            reader.fieldnames == ["path", "access", "bytes", "sha256", "schema", "records"],
            "Inventory fields",
        )
        for row in reader:
            name = row["path"]
            schema = schemas[row["schema"]]
            if name.startswith("models/") and name.endswith(".json"):
                schema = dict(schema, features=features)
            asset = Asset(
                name,
                row["sha256"],
                int(row["bytes"]),
                schema,
                None if row["records"] == "" else int(row["records"]),
            )
            require(None not in row and asset.access == row["access"], "Invalid inventory row or access")
            assets[name] = asset
    require(
        len({p.casefold() for p in assets}) == len(assets) == index["assets"] == reader.line_num - 1
        and sum(a.access == "restricted" for a in assets.values()) == index["restricted"]
        and DASHBOARD <= assets.keys(),
        "Duplicate or incomplete inventory",
    )
    prior = risk_profiles.read_object(root / "docs/baseline-03515bd.json")
    require(prior["head"] == baseline["commit"] and len(prior["artifacts"]) == 39, "Unknown baseline")
    for name, record in prior["artifacts"].items():
        require(
            (assets[name].size, assets[name].sha256) == (record["bytes"], record["sha256"]),
            "Inventory disagrees with original evidence",
        )
    sources = risk_profiles.read_object(root / "docs/p0c/sources.json")["sources"]
    captures = {
        asset.path: (asset.size, asset.sha256)
        for asset in assets.values()
        if asset.path.startswith("Datasets/research/p0c/")
    }
    require(
        len(sources) == len(captures) == 20
        and captures
        == {
            "Datasets/research/p0c/" + item["filename"]: (item["bytes"], item["sha256"])
            for item in sources
        },
        "Inventory disagrees with the capture register",
    )
    if scope == "full":
        check_research_checkout(root)
    return [asset for asset in assets.values() if scope == "full" or asset.path in DASHBOARD]


def _redirected(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def location(root: Path, name: str) -> str:
    """Inspect each component without following symbolic links or Windows junctions."""
    current = root
    parts = name.split("/")
    try:
        for part in ["", *parts[:-1]]:
            current = current / part
            info = current.lstat()
            if _redirected(info) or not stat.S_ISDIR(info.st_mode):
                return "unsupported"
        info = (current / parts[-1]).lstat()
        if _redirected(info):
            return "unsupported"
        if stat.S_ISREG(info.st_mode):
            return "file"
        if stat.S_ISDIR(info.st_mode):
            return "directory"
        return "unsupported"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unreadable"


def unlisted(root: Path, assets: list[Asset]) -> list[str]:
    """Account for unexpected inputs without reading them or following redirects."""
    known = {a.path for a in assets}
    extra = []
    pending = [folder for folder in RESTRICTED + REPOSITORY if location(root, folder) == "directory"]
    while pending:
        folder = pending.pop()
        for path in (root / folder).iterdir():
            name = path.relative_to(root).as_posix()
            if name in known or name == "artifacts/replay/generated":
                continue
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode) and not _redirected(info):
                pending.append(name)
            else:
                extra.append(name)
    return sorted(extra)


def check_file(path: Path, asset: Asset) -> str:
    try:
        if path.stat().st_size != asset.size or risk_profiles.sha256(path) != asset.sha256:
            return "corrupt"
        validate_schema(path, asset)
    except OSError:
        return "unreadable"
    except (ValueError, TypeError, KeyError, csv.Error, RecursionError):
        return "invalid_schema"
    return "verified"


def inspect(root: Path, asset: Asset) -> str:
    if not asset.supported:
        return "unsupported"
    state = location(root, asset.path)
    if state != "file":
        return "unsupported" if state == "directory" else state
    return check_file(root / asset.path, asset)


def _publish(source: Path, root: Path, asset: Asset) -> None:
    """Copy to a sibling file. Publish independently of the donor without replacing any destination."""
    target = root / asset.path
    require(
        location(root, asset.path) == "missing" and location(source, asset.path) == "file",
        "Changed source or destination",
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    require(location(root, asset.path) == "missing", "Changed destination")
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".cie-", delete=False) as temp:
            staged = Path(temp.name)
            with (source / asset.path).open("rb") as reader:
                shutil.copyfileobj(reader, temp)
        require(check_file(staged, asset) == "verified", "Staged content did not verify")
        os.link(staged, target)
    finally:
        if staged is not None:
            staged.unlink()


def run(
    root: Path,
    assets: list[Asset],
    *,
    source: Path | None = None,
    dry_run: bool = False,
    exact: bool = False,
) -> dict:
    counts = Counter()
    issues = []
    pending = []

    def problem(name, state, access, where):
        if state == "missing":
            action = (
                "Request an authorized relative-path copy from the custodian and run restore --source."
                if access == "restricted"
                else "Recover the tracked file from a fresh checkout with .gitattributes."
            )
        else:
            action = ACTIONS[state]
        issues.append(
            {"path": name, "state": state, "access": access, "location": where, "action": action}
        )

    for asset in assets:
        state = inspect(root, asset)
        where = "destination"
        if state == "missing" and asset.access == "restricted" and source is not None:
            where = "source"
            state = inspect(source, asset)
            if state == "verified":
                pending.append(asset)
                state = "ready"
        counts[state] += 1
        if state not in {"verified", "ready"}:
            problem(asset.path, state, asset.access, where)
    if exact:
        for name in unlisted(root, assets):
            counts["unlisted"] += 1
            problem(name, "unlisted", "unknown", "destination")
    restored = 0
    if not issues and source is not None and not dry_run:
        for asset in pending:
            counts.subtract(ready=1)
            try:
                _publish(source, root, asset)
            except (OSError, ValueError):
                problem(asset.path, "copy_failed", asset.access, "destination")
                counts["copy_failed"] += 1
                break
            counts["verified"] += 1
            restored += 1
    return {
        "status": "failed" if issues else "ok",
        "checked": len(assets),
        "restricted": sum(a.access == "restricted" for a in assets),
        "planned": len(pending),
        "restored": restored,
        "counts": dict(+counts),
        "issues": issues,
    }


def validate_report(path: Path, source: Path | None) -> None:
    """A diagnostic must never become an input, even when that input is absent."""
    require(path.suffix.lower() == ".json" and not os.path.lexists(path), "Choose a new .json report")
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT):
        require(
            resolved.is_relative_to(ROOT / "artifacts/generated"),
            "Write reports under artifacts/generated",
        )
    if source is not None:
        donor = source.resolve()
        require(
            not any(resolved.is_relative_to(donor / folder) for folder in RESTRICTED + REPOSITORY),
            "Keep reports outside source inputs",
        )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("verify", "restore"):
        sub = commands.add_parser(command)
        sub.add_argument("--scope", choices=["full", "dashboard"], default="full")
        sub.add_argument(
            "--report", type=Path, help="new JSON under artifacts/generated or outside the checkout"
        )
        if command == "restore":
            sub.add_argument(
                "--source",
                type=Path,
                required=True,
                help="authorized local folder mirroring the inventory",
            )
            sub.add_argument(
                "--dry-run", action="store_true", help="check every needed source without copying"
            )
    args = parser.parse_args(argv)
    source = getattr(args, "source", None)
    dry = getattr(args, "dry_run", False)
    try:
        if args.report:
            validate_report(args.report, source)
        assets = load_catalog(ROOT, args.scope)
        report = run(ROOT, assets, source=source, dry_run=dry, exact=args.scope == "full")
        report.update(scope=args.scope, command=args.command, dry_run=dry)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            with args.report.open("x", encoding="utf-8") as stream:
                json.dump(report, stream, indent=2, allow_nan=False)
                stream.write("\n")
        print(json.dumps({k: v for k, v in report.items() if k != "issues"}))
        seen = set()
        for issue in report["issues"]:
            key = issue["state"], issue["access"], issue["location"]
            if key not in seen:
                print(json.dumps(issue))
                seen.add(key)
        if report["issues"]:
            print("See docs/reproducibility.md. Use --report with a new .json path for all findings.")
            return 1
    except CheckoutError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        print(
            f"Inventory or report error ({type(exc).__name__}). Check access, the reviewed manifests, "
            "and use an unused .json report under artifacts/generated.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
