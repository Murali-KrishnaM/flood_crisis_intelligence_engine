"""Private receipts omit question and passage fields. Generated drafts may repeat their wording."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from scripts.asset_schema import require
from scripts.assets import location
from scripts.risk_profiles import read_object

DIRECTORY = Path("artifacts/generated/policy-answers")
VERSION = "policy-answer-v1"
EXPLANATION = "policy-explanation-v1"
CROSSCHECK = "policy-crosscheck-v1"
PACKET = "policy-blind-review-v1"
STORES = {
    VERSION: DIRECTORY,
    EXPLANATION: Path("artifacts/generated/policy-explanations"),
    CROSSCHECK: Path("artifacts/generated/policy-crosschecks"),
    PACKET: Path("artifacts/generated/policy-blind-review"),
}


def receipt(question: str, result: dict, hits: list[dict], plan: dict | None) -> dict:
    stamp = datetime.fromisoformat(result["checked_at"])
    require(stamp.tzinfo == timezone.utc, "Invalid audit time")
    return {
        "version": VERSION,
        "checked_at": result["checked_at"],
        "query_sha256": hashlib.sha256(question.encode()).hexdigest(),
        "generation": result["generation"],
        "retrieved_ids": [h["chunk_id"] for h in hits],
        "model": result["model"],
        "selection": plan,
        "status": result["status"],
        "reason": result["reason"],
        "applicability": result["applicability"],
        "claims": [
            {
                k: c[k]
                for k in (
                    "claim_id",
                    "role",
                    "label",
                    "source",
                    "page",
                    "chunk_id",
                    "start",
                    "end",
                    "document_sha256",
                    "page_sha256",
                    "content_sha256",
                    "quote_sha256",
                )
            }
            for c in result["claims"]
        ],
    }


def _encode(record: dict) -> bytes:
    return (json.dumps(record, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()


def publish(root: Path, record: dict) -> str:
    version = record.get("version")
    require(version in STORES, "Unknown receipt type")
    data = _encode(record)
    require(len(data) <= 32_768, "Oversized receipt")
    key = hashlib.sha256(data).hexdigest()
    name = (STORES[version] / f"{key}.json").as_posix()
    path = root / name
    if version == PACKET and location(root, name) == "file":
        require(_encode(load(root, key, version=version)) == data, "Existing review packet differs")
        return key
    require(location(root, name) == "missing", "Unsafe or occupied audit path")
    path.parent.mkdir(parents=True, exist_ok=True)
    require(location(root, name) == "missing", "Audit destination changed")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        require(temp.read_bytes() == data, "Incomplete audit")
        os.link(temp, path)
    finally:
        if temp is not None:
            temp.unlink()
    require(_encode(load(root, key, version=version)) == data, "Published audit differs")
    return key


def load(root: Path, key: str, *, version: str = VERSION) -> dict:
    require(version in STORES, "Invalid audit store")
    require(isinstance(key, str) and bool(re.fullmatch("[0-9a-f]{64}", key)), "Invalid audit ID")
    name = (STORES[version] / f"{key}.json").as_posix()
    path = root / name
    require(location(root, name) == "file" and path.stat().st_size <= 32_768, "Unknown audit")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == key, "Audit digest mismatch")
    row = read_object(path)
    require(_encode(row) == data and row.get("version") == version, "Unrecognized audit format")
    return row
