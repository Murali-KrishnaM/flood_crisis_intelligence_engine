"""Prepare blind local source reviews. Comparing two sheets cannot change a release decision."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone

from policy_service import PolicyService
from scripts import policy_audit as audit
from scripts import policy_crosscheck
from scripts.asset_schema import require
from scripts.explanation_checks import LABELS
from scripts.policy_corpus import digest


def _packet(service: PolicyService, key: str, question: str) -> tuple[dict, dict]:
    decision = policy_crosscheck.review(service, key, question)
    record = audit.load(service.root, key, version=audit.CROSSCHECK)
    trace = record["trace"]
    require(trace and trace["draft"]["decision"] == "explain", "No draft to review")
    quotes = {q["claim_id"]: q for q in decision["evidence"]}
    rows = []
    for i, proposal in enumerate(trace["draft"]["claims"], 1):
        quote = quotes[decision["checks"][i - 1]["evidence_id"]]
        citation = {
            k: quote[k]
            for k in ("source", "title", "filename", "document_sha256", "page", "text", "start", "end")
        }
        rows.append({"id": i, "statement": proposal["statement"], "citation": citation})
    # The packet never contains the outcome, system checks, model names or receipt filename.
    case = digest([audit.PACKET, key, question, rows])
    items = [
        {"id": row["id"], "checked_original": False, "support": "", "responsive": "", "conflict": None}
        for row in rows
    ]
    return {
        "version": audit.PACKET,
        "question": question,
        "items": rows,
        "sheet": {"case": case, "reviewer": "", "date": "", "items": items},
    }, decision


def make(service: PolicyService, key: str, question: str) -> dict:
    return _packet(service, key, question)[0]


def export(service: PolicyService, key: str, question: str) -> dict:
    packet = make(service, key, question)
    file_id = audit.publish(service.root, packet)
    path = audit.STORES[audit.PACKET] / (file_id + ".json")
    return {"private_file": path.as_posix(), "drafts": len(packet["items"])}


def _validate(template, sheet, earliest):
    require(
        isinstance(sheet, dict)
        and set(sheet) == set(template)
        and sheet["case"] == template["case"]
        and isinstance(sheet["reviewer"], str)
        and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{1,31}", sheet["reviewer"])
        and isinstance(sheet["date"], str)
        and isinstance(sheet["items"], list)
        and len(sheet["items"]) == len(template["items"]),
        "Invalid or mismatched assessment sheet",
    )
    day = date.fromisoformat(sheet["date"])
    require(
        earliest <= day <= datetime.now(timezone.utc).date() and day.isoformat() == sheet["date"],
        "Invalid review date",
    )
    for form, row in zip(template["items"], sheet["items"]):
        require(
            isinstance(row, dict)
            and set(row) == set(form)
            and type(row["id"]) is int
            and row["id"] == form["id"]
            and row["checked_original"] is True
            and row["support"] in LABELS
            and row["responsive"] in ("Full", "Partial", "None")
            and type(row["conflict"]) is bool,
            "Unchecked or invalid assessment",
        )


def compare(service: PolicyService, key: str, question: str, left: dict, right: dict) -> dict:
    packet, result = _packet(service, key, question)
    for sheet in (left, right):
        _validate(packet["sheet"], sheet, datetime.fromisoformat(result["checked_at"]).date())
    require(left["reviewer"].casefold() != right["reviewer"].casefold(), "Duplicate reviewer code")
    disagreements = []
    flagged = []
    withheld = []
    for a, b in zip(left["items"], right["items"]):
        if a != b:
            disagreements.append(a["id"])
        approved = all(
            row["support"] == "Supported" and row["responsive"] == "Full" and not row["conflict"]
            for row in (a, b)
        )
        if result["claims"] and not approved:
            flagged.append(a["id"])
        elif not result["claims"] and approved:
            withheld.append(a["id"])
    return {
        "case": packet["sheet"]["case"],
        "agreement": len(packet["items"]) - len(disagreements),
        "disagreements": disagreements,
        "flagged_releases": flagged,
        "withheld_supported": withheld,
        "sheets_sha256": [digest(left), digest(right)],
    }
