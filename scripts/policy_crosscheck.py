"""Cross-check explanations without granting a second reviewer permission to override a veto."""

from __future__ import annotations

import re
import unicodedata

from policy_service import PolicyService
from scripts import policy_audit as audit
from scripts import policy_explain, policy_generation
from scripts import policy_second_review as second
from scripts.asset_schema import require
from scripts.policy_answer import Evidence, validate_question
from scripts.policy_claims import (
    candidates,
    check_attribution,
    check_plan,
    eligible,
    exclude_question,
)
from scripts.policy_corpus import digest
from scripts.policy_search import STOP

EXPLANATORY = re.compile(
    r"^(?:why|how (?:do|does|did|are|is|was|were|can|could|would|will|might|may|should|has|have|had))\b"
)
TIME_SUFFIX = re.compile(
    r"\b(?:before|after|until|during|since|following|at|on|in)\s+(?:the\s+)?(?:[\w-]+\s+){0,2}[\w-]+[.!?;]?$"
)
AUXILIARY = STOP | {"were", "was", "may", "must", "might", "being", "been", "its", "had", "also"}


def restates_question(question: str, statement: str) -> bool:
    """Veto a repeated premise with no new content beyond a short final time or place adjunct."""
    query = " ".join(unicodedata.normalize("NFKC", question).casefold().split())
    if not EXPLANATORY.match(query):
        return False

    def content(text):
        return {word[:4] for word in re.findall(r"[^\W_]+", text) if word not in AUXILIARY}

    answer = unicodedata.normalize("NFKC", statement).strip().casefold()
    return not (content(TIME_SUFFIX.sub("", answer)) - content(query))


def retrieve(service: PolicyService, question: str) -> Evidence:
    data = service.discover(question, native_only=True)
    require(data["status"] != "unavailable", "Supplement unavailable")
    hits = data["hits"]
    items = eligible(question, candidates(hits))
    for item in items:
        item["reader"] = data["proofs"].get(item["claim_id"])
    reason = None
    if exclude_question(question):
        reason = "out_of_scope"
    elif not hits:
        reason = "no_match"
    elif not items:
        reason = "no_statement"
    elif not any(item["reader"] for item in items):
        reason = "reader_mismatch"
    return Evidence(data["generation"], hits, items, reason)


def generate(question: str, items: list[dict]) -> dict:
    trace = policy_generation.generate(question, items)
    policy_generation.validate_trace(question, items, trace)
    bodies = second.requests(question, items, trace["draft"])
    return {"writer": trace, "second": second.submit(bodies, trace["model"]["version"])}


def adjudicate(question: str, statement: str, first: tuple[str, str], vote: dict) -> tuple[str, str]:
    """The second opinion and completeness check may veto, never rescue, a first decision."""
    if first[0] != "Supported":
        return first
    if vote["label"] != "Supported":
        return vote["label"], "second_review"
    if not vote["complete"]:
        return "Unverified", "incomplete"
    if restates_question(question, statement):
        return "Unverified", "restatement"
    return "Supported", "supported"


def assemble(question: str, context: Evidence, traces: dict | None, stamp: str) -> tuple[dict, dict]:
    if traces is not None:
        require(
            isinstance(traces, dict)
            and set(traces) == {"writer", "second"}
            and isinstance(traces["writer"], dict),
            "Invalid cross-check trace",
        )
    writer = traces["writer"] if traces else None
    review_trace = traces["second"] if traces else None
    result, record = policy_explain.assemble(question, context, writer, stamp)
    items = context.statements
    bodies = second.requests(question, items, writer["draft"]) if writer else []
    votes = second.validate(review_trace, bodies, writer["model"]["version"] if writer else None)
    result["reviewer"] = review_trace["model"] if review_trace else None
    quotes = {q["claim_id"]: q for q in result["evidence"]}
    checks = result["checks"]
    require(len(votes) == len(checks), "Unchecked claim")
    for i, (check, vote) in enumerate(zip(checks, votes)):
        quote = quotes[check["evidence_id"]]
        rivals = [int(n) for n, relation in vote["relations"].items() if relation == "contradiction"]
        for alt in sorted(rivals):
            ref = writer["draft"]["claims"][i]["id"]
            alternatives = check_plan(question, items, {"decision": "conflict", "ids": [ref, alt]})
            quotes.update({q["claim_id"]: q for q in alternatives})
        sentence = writer["draft"]["claims"][i]["statement"]
        label, reason = adjudicate(question, sentence, (check["label"], check["reason"]), vote)
        if label == "Supported" and not quote["reader"]:
            label, reason = "Unverified", "reader_mismatch"
        check.update(
            first_label=check["label"],
            first_reason=check["reason"],
            second_label=vote["label"],
            complete=vote["complete"],
            reader_match=bool(quote["reader"]),
            second_opposing_ids=[items[n - 1]["claim_id"] for n in sorted(rivals)],
            comparison_count=len(vote["relations"]),
            label=label,
            reason=reason,
        )
    result["evidence"] = list(quotes.values())
    check_attribution(context.hits, result["evidence"])
    if any(q["role"] == "alternative" for q in quotes.values()):
        result.update(
            status="conflict", reason="conflict", claims=[], notice=policy_explain.MESSAGES["conflict"]
        )
    elif any(c["label"] != "Supported" for c in checks):
        result.update(
            status="insufficient_evidence",
            reason="failed_checks",
            claims=[],
            notice="The draft did not pass every check. Compare the original text below.",
        )
    elif result["status"] == "explained":
        require(
            len(result["claims"]) == len(checks) > 0 and all(q["reader"] for q in quotes.values()),
            "Incomplete corroboration",
        )
        result["notice"] = (
            "Checked by two local models against archived text. Review the cited pages for context."
        )
    record.update(
        version=audit.CROSSCHECK,
        second=review_trace,
        reason=result["reason"],
        status=result["status"],
        checks=checks,
        evidence=[{**policy_explain.evidence_record(q), "reader": q["reader"]} for q in quotes.values()],
        released_ids=[c["claim_id"] for c in result["claims"]],
    )
    return result, record


def ask(service: PolicyService, question: str) -> dict:
    return policy_explain.run(service, question, retrieve, generate, assemble)


def review(service: PolicyService, key: str, question: str) -> dict:
    """Reconstruct both isolated requests, the reader match and decision without new inference."""
    validate_question(question)
    record = audit.load(service.root, key, version=audit.CROSSCHECK)
    context = retrieve(service, question)
    traces = {"writer": record["trace"], "second": record["second"]}
    result, expected = assemble(
        question,
        context,
        traces if any(v is not None for v in traces.values()) else None,
        record["checked_at"],
    )
    require(digest(record) == digest(expected), "Incompatible cross-check record")
    return {**result, "audit_id": key}
