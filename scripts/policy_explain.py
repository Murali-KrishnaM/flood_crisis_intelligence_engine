"""Generate and review evidence-bound local explanations without changing historical replay."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import policy_audit as audit
from scripts import policy_generation as generation
from scripts import policy_ollama as ollama
from scripts.asset_schema import require
from scripts.explanation_checks import assess
from scripts.policy_answer import (
    MODEL_SLOT,
    NOTICES,
    Evidence,
    retrieve_evidence,
    validate_question,
)
from scripts.policy_claims import check_attribution, check_plan
from scripts.policy_corpus import digest

MESSAGES = {
    **NOTICES,
    "supported": "Read this summary in the context of the cited archive. Current applicability is unverified.",
    "failed_checks": "The draft failed one or more checks. The explanation was withheld. Review the cited text.",
    "conflict": "The model flagged a possible disagreement. Compare the original passages.",
    "invalid_response": "The explanation or its review failed validation. No explanation was released.",
    "audit_failed": "The private record could not be verified. No explanation was released.",
    "reader_mismatch": "The PDF readers could not confirm the same text. Review the original page.",
}


def _unavailable(reason: str) -> dict:
    return {
        "status": "unavailable",
        "reason": reason,
        "notice": MESSAGES[reason],
        "claims": [],
        "evidence": [],
        "checks": [],
    }


def _resolve(question: str, context: Evidence, trace: dict):
    """Labels describe entailment from cited text. Never publish a partially checked synthesis."""
    items = context.statements
    generation.validate_trace(question, items, trace)
    draft = trace["draft"]
    if draft["decision"] == "insufficient_evidence":
        return "insufficient_evidence", "not_supported", [], [], []
    selected = {}
    checks = []
    claims = []
    if draft["decision"] == "conflict":
        refs = [claim["id"] for claim in draft["claims"]]
        quotes = check_plan(question, items, {"decision": "conflict", "ids": refs})
        check_attribution(context.hits, quotes)
        return "conflict", "conflict", [], quotes, []
    alternatives = set()
    for position, proposal in enumerate(draft["claims"]):
        ref = proposal["id"]
        item = selected[ref] = items[ref - 1]
        sentence = proposal["statement"]
        vote = trace["votes"][position]
        label, reason = assess(question, item["text"], sentence, vote, title=item["title"])
        alt = vote["opposing_id"]
        if alt:
            check_plan(question, items, {"decision": "conflict", "ids": [ref, alt]})
            selected[alt] = items[alt - 1]
            alternatives.update((ref, alt))
        quote_id = item["claim_id"]
        claim_id = digest([quote_id, sentence])
        checks.append(
            {
                "claim_id": claim_id,
                "evidence_id": quote_id,
                "label": label,
                "reason": reason,
                "model_label": vote["label"],
                "relevant": vote["relevant"],
                "opposing_evidence_id": selected[alt]["claim_id"] if alt else None,
            }
        )
        claims.append(
            {"claim_id": claim_id, "evidence_id": quote_id, "label": label, "statement": sentence}
        )
    quotes = [
        {**e, "role": "alternative" if ref in alternatives else "evidence", "label": "Supported"}
        for ref, e in selected.items()
    ]
    check_attribution(context.hits, quotes)
    if alternatives:
        return "conflict", "conflict", [], quotes, checks
    if any(c["label"] != "Supported" for c in claims):
        return "insufficient_evidence", "failed_checks", [], quotes, checks
    return "explained", "supported", claims, quotes, checks


def evidence_record(quote: dict) -> dict:
    return {
        k: quote[k]
        for k in (
            "claim_id",
            "chunk_id",
            "source",
            "page",
            "start",
            "end",
            "document_sha256",
            "page_sha256",
            "quote_sha256",
            "content_sha256",
            "role",
        )
    }


def assemble(question: str, context: Evidence, trace: dict | None, stamp: str) -> tuple[dict, dict]:
    require(datetime.fromisoformat(stamp).tzinfo == timezone.utc, "Invalid time")
    if context.abstention:
        require(trace is None, "Unexpected inference")
        status, reason, claims, quotes, checks = "insufficient_evidence", context.abstention, [], [], []
    else:
        status, reason, claims, quotes, checks = _resolve(question, context, trace)
    common = {
        "generation": context.generation,
        "status": status,
        "reason": reason,
        "applicability": "Unverified",
        "checked_at": stamp,
        "checks": checks,
    }
    result = {
        **common,
        "notice": MESSAGES[reason],
        "model": trace["model"] if trace else None,
        "claims": claims,
        "evidence": quotes,
    }
    record = {
        **common,
        "version": audit.EXPLANATION,
        "query_sha256": hashlib.sha256(question.encode()).hexdigest(),
        "retrieved_ids": [h["chunk_id"] for h in context.hits],
        "trace": trace,
        "evidence": [evidence_record(q) for q in quotes],
        "released_ids": [c["claim_id"] for c in claims],
    }
    return result, record


def explain(service: PolicyService, question: str) -> dict:
    return run(service, question, retrieve_evidence, generation.generate, assemble)


def run(service: PolicyService, question: str, retrieve, generate, resolve) -> dict:
    """Share input, lock, evidence refresh and private publication across explanation modes."""
    validate_question(question)
    try:
        initial = retrieve(service, question)
    except (OSError, ValueError):
        return _unavailable("source_unavailable")
    trace = None
    if not initial.abstention:
        if not MODEL_SLOT.acquire(blocking=False):
            return _unavailable("busy")
        try:
            trace = generate(question, initial.statements)
        except ollama.ModelError as exc:
            return _unavailable(str(exc) if str(exc) in MESSAGES else "invalid_response")
        except (ValueError, RecursionError):
            return _unavailable("invalid_response")
        finally:
            MODEL_SLOT.release()
        try:
            current = retrieve(service, question)
            if current != initial:
                return _unavailable("source_unavailable")
            initial = current
        except (OSError, ValueError):
            return _unavailable("source_unavailable")
    try:
        result, record = resolve(question, initial, trace, datetime.now(timezone.utc).isoformat())
    except (ValueError, ollama.ModelError):
        return _unavailable("invalid_response")
    try:
        result["audit_id"] = audit.publish(service.root, record)
    except (OSError, ValueError, RecursionError):
        return _unavailable("audit_failed")
    return result


def review(service: PolicyService, key: str, question: str) -> dict:
    """Recheck current evidence, stored decisions, requests and labels without new inference."""
    validate_question(question)
    record = audit.load(service.root, key, version=audit.EXPLANATION)
    context = retrieve_evidence(service, question)
    result, expected = assemble(question, context, record["trace"], record["checked_at"])
    require(digest(record) == digest(expected), "Incompatible explanation record")
    return {**result, "audit_id": key}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("status")
    actions.add_parser("ask").add_argument("question")
    replay = actions.add_parser("review")
    replay.add_argument("audit_id")
    replay.add_argument("question")
    args = parser.parse_args(argv)
    service = PolicyService(ROOT)
    try:
        if args.action == "status":
            state = service.status()["retrieval_state"]
            result = {
                "retrieval": state,
                "ollama": generation.identity(),
                "status": "ready" if state == "READY" else "unavailable",
            }
        elif args.action == "ask":
            result = explain(service, args.question)
        else:
            result = review(service, args.audit_id, args.question)
        print(json.dumps(result, indent=2, allow_nan=False, sort_keys=True))
        return int(result["status"] == "unavailable")
    except (OSError, ValueError, TypeError, KeyError, RecursionError, ollama.ModelError) as exc:
        if args.action == "review":
            message = "Replay failed. Verify the ID, question, snapshot, model configuration and prompt versions."
        elif isinstance(exc, ollama.ModelError):
            message = MESSAGES.get(str(exc), MESSAGES["invalid_response"])
        else:
            message = "Check the question and verified sources."
        print(message, file=sys.stderr)
        return 1
    finally:
        service.close()


if __name__ == "__main__":
    raise SystemExit(main())
