"""Shared offline integrity checks for P0-C evidence and exclusive research outputs."""

from __future__ import annotations

import json
from pathlib import Path

from source_provenance import local_digest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs/p0c/sources.json"


def verify_sources(folder: Path) -> dict[str, str]:
    """Retain individual missing/changed statuses, even for context-only evidence."""
    status = {}
    for entry in json.loads(SOURCES.read_text(encoding="utf-8"))["sources"]:
        path = folder / entry["filename"]
        if not path.is_file():
            state = "missing"
        elif path.stat().st_size != entry["bytes"] or local_digest(path) != entry["sha256"]:
            state = "changed"
        else:
            state = "matched"
        status[entry["id"]] = state
    return status


def save_report(path: Path, result: dict) -> None:
    """Write the completion record last, with hashes of all local tables."""
    result["outputs"] = {p.name: local_digest(p) for p in sorted(path.parent.glob("*.csv"))}
    with path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
