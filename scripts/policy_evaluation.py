"""Evaluate page retrieval on fixed local questions. Never treat a match as a verified claim."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

QUESTIONS = Path(__file__).resolve().parents[1] / "tests/fixtures/policy_queries.json"
CHALLENGE = QUESTIONS.with_name("policy_challenge.json")


def evaluate(questions: list[dict], search) -> dict:
    ranks = {}
    controls = {}
    for item in questions:
        identifier = item["id"]
        hits = search(item["query"])[:5]
        if identifier in ranks or identifier in controls:
            raise ValueError("Duplicate evaluation ID")
        if item["source"] is None:
            controls[identifier] = not hits
        else:
            ranks[identifier] = next(
                (
                    rank
                    for rank, hit in enumerate(hits, 1)
                    if (hit["source"], hit["page"]) == (item["source"], item["page"])
                ),
                None,
            )
    if not ranks:
        raise ValueError("Expected at least one target page")
    return {
        "targets": len(ranks),
        "controls": len(controls),
        "recall_at_1": sum(v == 1 for v in ranks.values()) / len(ranks),
        "recall_at_5": sum(v is not None for v in ranks.values()) / len(ranks),
        "mrr_at_5": sum(1 / v for v in ranks.values() if v) / len(ranks),
        "no_hit_controls": sum(controls.values()),
        "page_ranks": ranks,
        "control_abstentions": controls,
    }


def benchmark(search, questions: Path = QUESTIONS) -> dict:
    raw = questions.read_bytes().replace(b"\r\n", b"\n")
    return {"queries_lf_sha256": hashlib.sha256(raw).hexdigest(), **evaluate(json.loads(raw), search)}


def check_citations(index, snapshot: dict) -> int:
    """Verify every locator, excerpt, digest and source link, including unranked chunks."""
    from scripts.policy_corpus import digest

    docs = {s["identifier"]: s for s in snapshot["identity"]["sources"]}
    pages = {
        (row["source"], row["page"]): row["text"]
        for row in snapshot["pages"]
        if row["status"] == "indexed"
    }
    covered = set()
    for hit in index.entries:
        key = hit["source"], hit["page"]
        page = pages.get(key, "")
        start, end = hit["start"], hit["end"]
        doc = docs[hit["source"]]
        content = page[start:end]
        checksum = hashlib.sha256(content.encode()).hexdigest()
        expected = digest([hit["source"], doc["sha256"], hit["page"], start, end, checksum])
        if not (
            0 <= start < end <= len(page)
            and hit["title"] == doc["title"]
            and hit["filename"] == Path(doc["path"]).name
            and doc["sha256"] == hit["document_sha256"]
            and hashlib.sha256(page.encode()).hexdigest() == hit["page_sha256"]
            and hit["excerpt"] == content
            and hit["content_sha256"] == checksum
            and hit["chunk_id"] == expected
            and index.resolve(expected) == hit
        ):
            raise ValueError("Invalid policy citation")
        covered.add(key)
    if covered != pages.keys():
        raise ValueError("Missing citation for indexed page")
    return len(index.entries)
