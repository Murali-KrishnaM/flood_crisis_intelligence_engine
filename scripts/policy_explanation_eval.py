"""Measure policy explanation retrieval, releases and claim review separately, without publishing text."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import policy_answer_eval as answers
from scripts import policy_audit as audit
from scripts import policy_explain as explanations
from scripts import policy_generation as model
from scripts import policy_ollama as ollama
from scripts.asset_schema import require
from scripts.explanation_checks import LABELS, assess, validate_draft, validate_vote
from scripts.policy_corpus import catalog, digest, load_snapshot
from scripts.policy_ollama import ModelError
from scripts.risk_profiles import read_object

SETS = {**answers.SETS, "independent": ROOT / "tests/fixtures/policy_explanation_challenge.json"}
REFERENCE = ROOT / "docs/explanation-evaluation.json"
VERIFICATION = ROOT / "tests/fixtures/policy_verification.json"


def _case(targets, hits, result, trace_sha256):
    released = result["status"] == "explained"
    claims = result["claims"]
    quotes = result["evidence"]
    checks = result["checks"]
    require(
        result["status"] in ("explained", "insufficient_evidence", "conflict")
        and bool(claims) == released
        and all(q["label"] == "Supported" for q in quotes),
        "Unexpected result or unverified source",
    )
    linked = {q["claim_id"]: q for q in quotes}
    if released:
        require(
            len(claims) == len(quotes) == len(checks) == len(linked)
            and {c["evidence_id"] for c in claims} == set(linked)
            and len({c["claim_id"] for c in claims}) == len(claims)
            and all(
                c["label"] == check["label"] == check["model_label"] == "Supported"
                and check["reason"] == "supported"
                and check["relevant"] is True
                and check["opposing_evidence_id"] is None
                and c["claim_id"] == check["claim_id"]
                and c["evidence_id"] == check["evidence_id"]
                for c, check in zip(claims, checks)
            ),
            "Unsupported or untraceable claim",
        )
    wording = {}
    for claim in claims:
        wording.setdefault(claim["statement"], []).append(linked[claim["evidence_id"]]["text"])
    return {
        "target": bool(targets),
        "retrieved": answers.contains(hits, targets),
        "status": result["status"],
        "reason": result["reason"],
        "cited_target": released and answers.contains(quotes, targets),
        "distinct_statements": len(wording),
        "different_wording": sum(
            all(sentence.casefold() not in quote.casefold() for quote in texts)
            for sentence, texts in wording.items()
        ),
        "released": [c["claim_id"] for c in claims],
        "citations": [q["claim_id"] for q in quotes],
        "checks": [[v["label"], v["reason"]] for v in checks],
        "trace_sha256": trace_sha256,
    }


def measure(questions, run):
    cases = {}
    for q in questions:
        require(q["id"] not in cases, "Duplicate question")
        hits, result, fingerprint = run(q["query"])
        cases[q["id"]] = _case(q["targets"], hits, result, fingerprint)
    targets = [r for r in cases.values() if r["target"]]
    controls = [r for r in cases.values() if not r["target"]]
    require(targets and controls, "Missing targets or controls")
    return {
        "targets": len(targets),
        "controls": len(controls),
        "retrieval_hits": sum(r["retrieved"] for r in targets),
        "explained": sum(r["status"] == "explained" for r in targets),
        "cited_target_hits": sum(r["cited_target"] for r in targets),
        "control_abstentions": sum(r["status"] == "insufficient_evidence" for r in controls),
        "withheld": sum(r["reason"] == "failed_checks" for r in cases.values()),
        "generated_claims": sum(len(r["released"]) for r in cases.values()),
        "distinct_statements": sum(r["distinct_statements"] for r in cases.values()),
        "different_wording": sum(r["different_wording"] for r in cases.values()),
        "checked_statements": sum(len(r["checks"]) for r in cases.values()),
        "cases": cases,
    }


def settings():
    return {
        "selection_prompt": digest(model.SELECT),
        "generator_prompt": digest(model.WRITE),
        "review_prompt": digest(model.VERIFY),
        "options": model.OPTIONS.copy(),
    }


def verify_proposals(runtime: dict) -> dict:
    """Probe the deployed review and veto logic on hand-labelled, non-corpus drafts."""
    rows = json.loads(VERIFICATION.read_bytes())
    cases = {}
    negative = accepted = incorrect = correct = opposing = false_conflicts = 0
    for row in rows:
        require(row["id"] not in cases and row["label"] in LABELS, "Invalid verification case")
        items = [{"source": "A", "text": row["source"], "title": "Test record", "page": 1}]
        if "other" in row:
            items.append({"source": "B", "text": row["other"], "title": "Comparison record", "page": 1})
        claim = {"id": 1, "statement": row["statement"]}
        validate_draft({"decision": "explain", "claims": [claim]}, len(items))
        request = model.review_body(row["question"], items, claim)
        vote, meta = ollama.structured_chat(request, model.MODEL, model.MODEL_DIGEST)
        require(meta == {**runtime, "request_sha256": digest(request)}, "Reviewer drift")
        validate_vote(vote, 1, len(items))
        label, reason = assess(
            row["question"], row["source"], row["statement"], vote, title=items[0]["title"]
        )
        dispute = bool(vote["opposing_id"])
        supported = row["label"] == "Supported"
        correct += vote["label"] == row["label"]
        negative += not supported
        incorrect += not supported and label == "Supported"
        accepted += supported and not row.get("conflict") and label == "Supported" and not dispute
        opposing += row.get("conflict", False) and dispute
        false_conflicts += not row.get("conflict", False) and dispute
        cases[row["id"]] = {
            "request_sha256": digest(request),
            "vote": vote,
            "label": label,
            "reason": reason,
        }
    return {
        "fixture_sha256": digest(rows),
        "review_correct": correct,
        "non_supported": negative,
        "false_support": incorrect,
        "positive_releases": accepted,
        "conflict_hits": opposing,
        "false_conflicts": false_conflicts,
        "cases": cases,
    }


def evaluate(service, sets):
    snap = load_snapshot(service.root, catalog(service.root))
    generation = digest(snap)
    pages = {(p["source"], p["page"]): p["text"] for p in snap["pages"] if p["status"] == "indexed"}
    info = model.identity()
    locations = {}

    def run(question):
        search = service.search(question)
        require(search.get("generation") == generation, "Source drift")
        result = explanations.explain(service, question)
        require(
            result.get("generation") == generation and result.get("audit_id") is not None,
            "No verified response",
        )
        if result["model"]:
            require(result["model"] == info, "Runtime drift")
        key = result["audit_id"]
        require(explanations.review(service, key, question) == result, "Replay mismatch")
        for q in result["evidence"]:
            location = {
                k: q[k] for k in ("source", "page", "start", "end", "quote_sha256", "page_sha256")
            }
            text = pages[q["source"], q["page"]]
            span = text[q["start"] : q["end"]]
            require(
                q["text"] == span
                and hashlib.sha256(span.encode()).hexdigest() == q["quote_sha256"]
                and hashlib.sha256(text.encode()).hexdigest() == q["page_sha256"],
                "Quote mismatch",
            )
            locations[q["claim_id"]] = location
        trace = audit.load(service.root, key, version=audit.EXPLANATION)["trace"]
        return search["hits"], result, digest(trace)

    output = {
        "generation": generation,
        "model": info,
        "settings": settings(),
        "sets": {},
        "locations": locations,
    }
    for name, path in sets.items():
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        questions = json.loads(raw)
        answers.validate_targets(questions, pages)
        output["sets"][name] = {
            "fixture_lf_sha256": hashlib.sha256(raw).hexdigest(),
            **measure(questions, run),
        }
    return output


def verify_run(measured, reference):
    checks = measured["verification"]
    require(
        checks["non_supported"] > 0 and checks["false_support"] == 0 and checks["positive_releases"] > 0,
        "No supported examples or a falsely supported verification case",
    )
    require(measured["sets"], "Missing explanation cases")
    for data in measured["sets"].values():
        require(
            data["targets"] > 0
            and data["cited_target_hits"] > 0
            and data["controls"] > 0
            and data["control_abstentions"] == data["controls"],
            "No target hits or a failed control",
        )
    primary = reference["measured"]
    require(digest(primary) == reference["measurement_sha256"], "Invalid explanation reference")
    # The server version is included in every nonempty trace. Reconstruct a reviewed
    # runtime from its exact hashes while keeping all visible outcomes and settings fixed.
    version = measured.get("model", {}).get("version")
    if version in reference.get("additional_runtimes", {}):
        reference = reference["additional_runtimes"][version]
        primary = deepcopy(primary)
        primary["model"]["version"] = version
        for group, hashes in reference["trace_hashes"].items():
            for key, trace_hash in hashes.items():
                primary["sets"][group]["cases"][key]["trace_sha256"] = trace_hash
        require(digest(primary) == reference["measurement_sha256"], "Invalid runtime reference")
    actual = digest(measured)
    if actual == reference["measurement_sha256"]:
        return
    # A recorded reviewer vote can differ on a rejected draft. Never ignore an unknown
    # trace, a changed citation, a different decision or any difference in a released claim.
    for variant in reference.get("withheld_variants", []):
        if variant["measurement_sha256"] != actual:
            continue
        expected = deepcopy(primary)
        for change in variant["traces"]:
            case = expected["sets"][change["set"]]["cases"][change["id"]]
            require(
                case["status"] == "insufficient_evidence"
                and case["reason"] == "failed_checks"
                and not case["released"]
                and case["target"],
                "Invalid withheld case",
            )
            case["trace_sha256"] = change["trace_sha256"]
        require(digest(expected) == actual, "Unexpected difference in recorded run")
        return
    raise ValueError("Explanation measurement changed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Compare all claims with the reviewed reference"
    )
    args = parser.parse_args(argv)
    service = PolicyService(ROOT)
    try:
        result = evaluate(service, SETS)
        result["verification"] = verify_proposals(result["model"])
        print(json.dumps(result, indent=2, allow_nan=False))
        if args.check:
            verify_run(result, read_object(REFERENCE))
    except (ValueError, KeyError, TypeError, OSError, RecursionError, ModelError):
        print(
            "Explanation check failed. Inspect local sources, runtime, review results and private storage.",
            file=sys.stderr,
        )
        return 1
    finally:
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
