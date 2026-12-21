"""Answer local policy questions with checked excerpts and replay private receipts."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from threading import BoundedSemaphore
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import policy_audit as audit
from scripts import policy_ollama as ollama
from scripts.asset_schema import require
from scripts.policy_claims import (
    WeakEvidence,
    candidates,
    check_attribution,
    check_plan,
    eligible,
    exclude_question,
)
from scripts.policy_corpus import digest
from scripts.policy_search import terms

MODEL_SLOT = BoundedSemaphore(1)
NOTICES = {
    "selected": "The model selected these exact passages. Check the cited pages for context. Current applicability is unverified.",
    "conflict": "The model flagged a possible disagreement. Check both sources before drawing a conclusion.",
    "out_of_scope": "This tool only examines historical policy text. It cannot supply live information, personal advice or contact details.",
    "no_match": "No matching passage was found in the indexed pages. Try fewer terms.",
    "no_statement": "No complete eligible statement was found. Inspect the search results in context.",
    "not_supported": "The model found insufficient evidence for an answer. Try a more specific document question.",
    "weak_evidence": "The selected quotation did not pass the relevance check. Search the pages for more context.",
    "source_unavailable": "The policy snapshot is unavailable or has changed. Recheck the index.",
    "busy": "A local answer is already in progress. Try again when it finishes.",
    "service_unavailable": "The local Ollama service is unavailable. Policy search is still available.",
    "model_mismatch": "The reviewed local model is unavailable. Verify its name and digest.",
    "context_limit": "The evidence is too long for the local model. Narrow the question.",
    "invalid_response": "The model response failed validation. No answer was released.",
    "audit_failed": "The private record could not be verified. No answer was released.",
}


def _unavailable(reason: str) -> dict:
    return {"status": "unavailable", "reason": reason, "notice": NOTICES[reason], "claims": []}


class Evidence(NamedTuple):
    generation: str
    hits: list[dict]
    statements: list[dict]
    abstention: str | None


def retrieve_evidence(service: PolicyService, question: str) -> Evidence:
    if exclude_question(question):
        summary = service.status()["index"]
        require(summary is not None, "Snapshot unavailable")
        return Evidence(summary["generation"], [], [], "out_of_scope")
    data = service.search(question)
    require(data["status"] != "unavailable", "Snapshot unavailable")
    hits = data["hits"]
    items = eligible(question, candidates(hits))
    reason = "no_match" if not hits else "no_statement" if not items else None
    return Evidence(data["generation"], hits, items, reason)


def _build(question: str, context: Evidence, plan: dict | None, model: dict | None, stamp: str):
    generation, hits, items, reason = context
    claims = []
    status = "insufficient_evidence"
    if reason:
        require(plan is None and model is None, "Unexpected inference")
    else:
        require(
            isinstance(model, dict)
            and set(model) == {"model", "version", "digest", "request_sha256"}
            and model["model"] == ollama.MODEL
            and model["digest"] == ollama.MODEL_DIGEST
            and isinstance(model["version"], str)
            and re.fullmatch(r"\d+\.\d+\.\d+", model["version"]) is not None
            and model["request_sha256"] == digest(ollama.request_body(question, items)),
            "Invalid model metadata",
        )
        try:
            claims = check_plan(question, items, plan)
            reason = {
                "answer": "selected",
                "conflict": "conflict",
                "insufficient_evidence": "not_supported",
            }[plan["decision"]]
        except WeakEvidence:
            reason = "weak_evidence"
        if claims:
            check_attribution(hits, claims)
            status = "conflict" if reason == "conflict" else "answered"
    result = {
        "status": status,
        "reason": reason,
        "notice": NOTICES[reason],
        "generation": generation,
        "claims": claims,
        "applicability": "Unverified",
        "model": model,
        "checked_at": stamp,
    }
    return result, audit.receipt(question, result, hits, plan)


def validate_question(question):
    terms(question)
    try:
        question.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Use valid Unicode text") from None


def answer(service: PolicyService, question: str) -> dict:
    validate_question(question)
    try:
        initial = retrieve_evidence(service, question)
    except (ValueError, OSError):
        return _unavailable("source_unavailable")
    plan = model = None
    if not initial.abstention:
        if not MODEL_SLOT.acquire(blocking=False):
            return _unavailable("busy")
        try:
            plan, model = ollama.select(question, initial.statements)
        except ollama.ModelError as exc:
            return _unavailable(str(exc) if str(exc) in NOTICES else "invalid_response")
        finally:
            MODEL_SLOT.release()
        # Re-resolve against fresh evidence after inference, outside the model lock.
        try:
            fresh = retrieve_evidence(service, question)
            if fresh != initial:
                return _unavailable("source_unavailable")
            initial = fresh
        except (OSError, ValueError):
            return _unavailable("source_unavailable")
    try:
        result, record = _build(question, initial, plan, model, datetime.now(timezone.utc).isoformat())
    except (ValueError, ollama.ModelError):
        return _unavailable("invalid_response")
    try:
        result["audit_id"] = audit.publish(service.root, record)
    except (OSError, ValueError):
        return _unavailable("audit_failed")
    return result


def review(service: PolicyService, key: str, question: str) -> dict:
    """Re-run retrieval and checks without asking a model to recreate an old decision."""
    validate_question(question)
    record = audit.load(service.root, key)
    context = retrieve_evidence(service, question)
    result, expected = _build(
        question, context, record["selection"], record["model"], record["checked_at"]
    )
    require(digest(expected) == digest(record), "Question or evidence differs from audit")
    return {**result, "audit_id": key}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    cmd.add_parser("status")
    cmd.add_parser("ask").add_argument("question")
    replay = cmd.add_parser("review")
    replay.add_argument("audit_id")
    replay.add_argument("question")
    args = parser.parse_args(argv)
    service = PolicyService(ROOT)
    try:
        if args.command == "status":
            state = service.status()["retrieval_state"]
            result = {
                "retrieval": state,
                "ollama": ollama.identity(),
                "status": "ready" if state == "READY" else "unavailable",
            }
        elif args.command == "review":
            result = review(service, args.audit_id, args.question)
        else:
            result = answer(service, args.question)
        print(json.dumps(result, indent=2, allow_nan=False))
        return int(result["status"] == "unavailable")
    except (OSError, ValueError, TypeError, KeyError, RecursionError, ollama.ModelError) as exc:
        if args.command == "review":
            message = (
                "Replay failed. Check the receipt ID, exact question, snapshot and original prompt "
                "configuration. See docs/claim_verification.md."
            )
        elif isinstance(exc, ollama.ModelError):
            message = NOTICES.get(str(exc), NOTICES["invalid_response"])
        else:
            message = "Check the question and verified sources. See docs/claim_verification.md."
        print(message, file=sys.stderr)
        return 1
    finally:
        service.close()


if __name__ == "__main__":
    raise SystemExit(main())
