"""Local provenance from the two RTFF manifests and the source inventory.

No network calls. Manifest timestamps are copied verbatim. The endpoint references
come from the collector code, not verified per-request network logs.
"""
from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd

if __package__:
    from .pipeline_common import load_json_file
else:
    from pipeline_common import load_json_file

MANIFESTS = {"arg": "argid", "reservoir": "tankid"}
ENDPOINTS = {
    "arg": "https://chennaifloodmonitor.tn.gov.in/Master/GetARGHistoricaldatafordashboard",
    "reservoir": "https://chennaifloodmonitor.tn.gov.in/Master/GetHistoricalDataForReservoir",
}
TILE = re.compile(r"\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}\.json")


def local_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _manifest_entries(root: Path, kind: str) -> list[dict]:
    manifest = Path("Datasets/raw/rtff") / kind / "_manifest.csv"
    identifier = MANIFESTS[kind]
    with (root / manifest).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {identifier, "sdate", "edate", "rows", "bytes", "fetched_at"}
        fields = reader.fieldnames or []
        if not required.issubset(fields) or len(set(fields)) != len(fields):
            raise ValueError(f"Incomplete or repeated manifest fields: {manifest}")
        entries = []
        for number, row in enumerate(reader, 1):
            if None in row or any(row[key] is None for key in required):
                raise ValueError(f"Malformed manifest data row {number} in {manifest}")
            station = row[identifier]
            if not station or not re.fullmatch(r"[a-zA-Z0-9_-]+", station):
                raise ValueError(f"Invalid station in {manifest} data row {number}")
            try:
                start, end = date.fromisoformat(row["sdate"]), date.fromisoformat(row["edate"])
                size, records = int(row["bytes"]), int(row["rows"])
            except ValueError as exc:
                raise ValueError(f"Invalid dates or counts in {manifest} data row {number}") from exc
            if start > end or min(size, records) < 0:
                raise ValueError(f"Invalid range or counts in {manifest} data row {number}")
            path = manifest.parent / station / f"{start}_{end}.json"
            entries.append(dict(source_id=f"rtff_{kind}:{station}", source_file=path.as_posix(),
                                manifest_file=manifest.as_posix(), manifest_data_row=number,
                                tile_start=row["sdate"], tile_end=row["edate"],
                                declared_bytes=size, declared_rows=records,
                                fetched_at=row["fetched_at"], acquisition_timezone="unknown"))
    if not entries:
        raise ValueError(f"Empty acquisition manifest: {manifest}")
    return entries


def _source(path: Path) -> tuple[str, str]:
    parts = path.parts
    if parts[0] == "knowledge_base":
        return "policy_pdf:" + path.as_posix(), "inventory"
    if parts[2] == "rainfall" and path.suffix.lower() == ".csv":
        return "historical_rainfall:" + path.as_posix(), "historical"
    if len(parts) >= 6 and parts[2] == "rtff" and parts[3] in MANIFESTS:
        if not parts[4].startswith("_") and TILE.fullmatch(path.name):
            return f"rtff_{parts[3]}:{parts[4]}", "tile"
    if parts[2] == "rtff":
        return "rtff_auxiliary", "inventory"
    return "raw_asset:" + path.as_posix(), "inventory"


def inventory(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retain every manifest row, missing reference and unlisted local file."""
    entries = [row for kind in MANIFESTS for row in _manifest_entries(root, kind)]
    counts = Counter(row["source_file"] for row in entries)
    files = [p for folder, pattern in (("Datasets/raw", "*"), ("knowledge_base", "*.pdf"))
             for p in (root / folder).rglob(pattern) if p.is_file()]
    for path in sorted(files):
        name = path.relative_to(root).as_posix()
        if name not in counts:
            entries.append({"source_file": name, "acquisition_timezone": "unknown"})

    for entry in entries:
        name = entry["source_file"]
        path = root / name
        source_id, role = _source(Path(name))
        entry.update(source_id=source_id, role=role, hash_origin="local_recalculation",
                     acquisition_sha256=None, redistribution="unknown")
        problems = []
        if counts[name] > 1:
            problems.append("duplicate_manifest_reference")
        if not path.is_file():
            problems.append("missing_file")
        else:
            entry["local_bytes"] = path.stat().st_size
            entry["local_sha256"] = local_digest(path)
            if counts[name] and entry["local_bytes"] != entry["declared_bytes"]:
                problems.append("byte_mismatch")
            if role == "tile":
                try:
                    records, _ = load_json_file(path)
                    if not isinstance(records, list):
                        raise ValueError("Expected a record array")
                    entry["local_rows"] = len(records)
                    if counts[name] and len(records) != entry["declared_rows"]:
                        problems.append("row_mismatch")
                except (OSError, ValueError):
                    problems.append("unreadable_tile")
        entry["integrity_status"] = "|".join(problems) or (
            "matched" if counts[name] else "unlisted_tile" if role == "tile" else "inventory_only")
    table = pd.DataFrame(entries)
    for col in ["manifest_data_row", "declared_bytes", "declared_rows", "local_bytes", "local_rows"]:
        table[col] = pd.array(table.get(col, [None] * len(table)), dtype="Int64")
    summaries = []
    for source, group in table.groupby("source_id", sort=True):
        kind = source.split(":")[0].removeprefix("rtff_")
        declared = group[group.manifest_data_row.notna()]
        summaries.append(dict(
            source_id=source, role=group.role.iloc[0], file_references=group.source_file.nunique(),
            files_present=group.loc[group.local_sha256.notna(), "source_file"].nunique(),
            manifest_entries=len(declared), matched_entries=int(group.integrity_status.eq("matched").sum()),
            unlisted_tiles=int(group.integrity_status.eq("unlisted_tile").sum()),
            requested_start=declared.tile_start.min() if len(declared) else None,
            requested_end=declared.tile_end.max() if len(declared) else None,
            collector_endpoint=ENDPOINTS.get(kind) if len(declared) else None,
            location_basis="scripts/rtff_scraper.py" if len(declared) else "unknown",
            acquisition_timezone="unknown", redistribution="unknown"))
    return pd.DataFrame(summaries), table
